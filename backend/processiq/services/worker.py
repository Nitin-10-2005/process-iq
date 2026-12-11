"""Single persistent DB queue worker. Failed/interrupted jobs need explicit retry."""
import json
import logging
import os
from threading import Event, Thread
from sqlalchemy import text
from processiq.database import engine, one
from processiq.security import Principal

logger = logging.getLogger(__name__)


def run_job(job, cases, stop):
    from langgraph.checkpoint.postgres import PostgresSaver
    from processiq.ai.agent import build_graph, initial_state, PROMPT_VERSION, GRAPH_VERSION
    from processiq.ai.provider import OllamaProvider
    def emit(kind, payload):
        with engine().begin() as connection:
            connection.execute(text('INSERT INTO run_events(run_id,kind,payload) VALUES(:id,:kind,CAST(:payload AS jsonb))'),
                               {'id': job['id'], 'kind': kind, 'payload': json.dumps(payload, default=str)})
            connection.execute(text('UPDATE agent_runs SET updated_at=now() WHERE id=:id'), {'id': job['id']})
    def cancelled():
        with engine().connect() as connection:
            row = one(connection, 'SELECT r.cancel_requested,u.active,u.role FROM agent_runs r JOIN app_users u ON u.id=r.owner_id WHERE r.id=:id', {'id': job['id']})
        return stop.is_set() or row['cancel_requested'] or not row['active'] or row['role'] != job['role']
    try:
        if cancelled():
            raise InterruptedError('Cancelled before execution')
        provider = OllamaProvider()
        inventory = provider.inventory()
        emit('configuration', {'models': [{'name': m['name'], 'digest': m['digest']} for m in inventory.get('models', [])],
                               'prompt_version': PROMPT_VERSION, 'graph_version': GRAPH_VERSION, 'attempt': job['attempt']})
        url = os.environ['DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://', 1)
        with PostgresSaver.from_conn_string(url) as saver:
            graph = build_graph(provider, Principal(job['owner_id'], job['role']), cases, emit, cancelled, saver)
            state = graph.invoke(initial_state(job['question']), {'configurable': {'thread_id': f"{job['id']}:{job['attempt']}"}, 'recursion_limit': 20})
        with engine().begin() as connection:
            connection.execute(text("UPDATE agent_runs SET status=CASE WHEN cancel_requested THEN 'cancelled' ELSE 'completed' END,result=CAST(:result AS jsonb),updated_at=now() WHERE id=:id AND status='running'"),
                               {'id': job['id'], 'result': json.dumps(state['result'])})
    except Exception as exc:
        status = 'cancelled' if isinstance(exc, InterruptedError) else 'failed'
        emit('failure', {'type': type(exc).__name__, 'message': 'Execution incomplete. Inspect service readiness and retry.'})
        with engine().begin() as connection:
            connection.execute(text('UPDATE agent_runs SET status=:status,error=:error,updated_at=now() WHERE id=:id AND status=\'running\''),
                               {'id': job['id'], 'status': status, 'error': type(exc).__name__})


def run_worker(cases, stop):
    while not stop.is_set():
        try:
            with engine().begin() as connection:
                # No auto-replay: abandoned leases become explicitly failed.
                connection.execute(text("UPDATE agent_runs SET status='failed',error='Interrupted execution; explicit retry required' WHERE status='running' AND updated_at<now()-interval '7 minutes'"))
                job = one(connection, "SELECT r.*,u.role,u.active FROM agent_runs r JOIN app_users u ON u.id=r.owner_id WHERE r.status='queued' ORDER BY r.created_at FOR UPDATE OF r SKIP LOCKED LIMIT 1")
                if job:
                    connection.execute(text("UPDATE agent_runs SET status='running',attempt=attempt+1,updated_at=now() WHERE id=:id"), {'id': job['id']})
                    job['attempt'] += 1
            if job:
                run_job(job, cases, stop)
            else:
                stop.wait(1)
        except Exception:
            logger.error('Worker database operation failed; retrying in five seconds')
            stop.wait(5)


def start_worker(cases):
    stop = Event()
    thread = Thread(target=run_worker, args=(cases, stop), daemon=True, name='processiq-worker')
    thread.start()
    return stop, thread
