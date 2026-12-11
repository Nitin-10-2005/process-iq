# Invoice intake and matching

Fictional training policy PI-MATCH. Applies only to the ProcessIQ synthetic demo.

## Intake standard operating procedure

Accounts Payable records the supplier invoice and links it to the corresponding purchase-order item. Preserve receipt references and the source record. Corrections add a new recorded event with the reason and the reference to the previous event.

## Three-way match

Compare the purchase-order line, goods receipt and supplier invoice for the same item. Check quantities, units and invoice amounts against the supporting records. If the receipt is missing or the quantity differs, hold the item for manual review and ask the receiving department to supply evidence.

For service purchases, check the documented service acceptance and the applicable procurement flow before treating missing goods receipt evidence as an exception.

## Invoice exceptions

A clearing event ahead of an invoice receipt is a screening finding. Accounts Payable reviews event chronology, import ordering and source references before deciding whether policy applies. Repeated corrections warrant review of the underlying records and may reflect legitimate updates.
