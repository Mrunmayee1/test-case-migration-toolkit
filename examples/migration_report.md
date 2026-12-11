# Migration report

- **Target project:** BookIt (synthetic example)
- **Source records:** 22
- **Migrated:** 18 test cases, 42 steps, 8 folders
- **Rejected:** 4 (see `rejects.csv`)
- **Warnings:** 12 on 11 rows

## Rejected rows (fix in the source and re-run)

| Row | Legacy ID | Reason |
|---|---|---|
| 11 | LEG-1010 | missing title |
| 12 | (none) | missing legacy ID |
| 13 | LEG-1012 | no steps |
| 15 | LEG-1001 | duplicate legacy ID (first seen on row 2) |

## Warnings (migrated, but worth a look)

### W201: 1 row(s)
- row 4 (LEG-1003): HTML was stripped from steps or expected result

### W202: 1 row(s)
- row 14 (LEG-1013): title truncated to 100 characters

### W203: 2 row(s)
- row 3 (LEG-1002): single expected result attached to the last step
- row 18 (LEG-1017): single expected result attached to the last step

### W204: 1 row(s)
- row 19 (LEG-1018): no expected results

### W205: 2 row(s)
- row 16 (LEG-1015): 4 steps but 2 expected results; paired by position
- row 17 (LEG-1016): 2 steps but 3 expected results; extras merged into the last step

### W207: 2 row(s)
- row 6 (LEG-1005): priority 'Highest' not mapped, used 'medium'
- row 9 (LEG-1008): no priority, used 'medium'

### W208: 1 row(s)
- row 17 (LEG-1016): type 'Exploratory' not mapped, used 'functional'

### W209: 1 row(s)
- row 20 (LEG-1019): no section, placed in 'Unsorted'

### W210: 1 row(s)
- row 10 (LEG-1009): same name as LEG-1007 in the same folder

## Folders

- `F001` Booking/Confirmation
- `F002` Booking/Seat selection
- `F003` Catalogue
- `F004` Checkout/Payment
- `F005` Checkout/Promo codes
- `F006` Login
- `F007` Refunds
- `F008` Unsorted

## Verification

All checks passed: every source row is accounted for, counts reconcile, step counts match the source.
