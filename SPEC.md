# SPEC: Office Beverage & Coffee Inventory Tracker

## Goal and scope

A self-hostable web app for a small group to manage its beverage stock, record consumption, and calculate what each person owes. The baseline MVP has four slices:

1. **Accounts, roles and authentication:** Consumers can register and log in; public registration creates a `consumer`. A trusted setup assigns the `beverage_manager` role. Managers can also act as consumers.
2. **Beverage inventory:** Managers create, view, update, and delete beverages, including descriptions and images. Consumers can view the available beverages.
3. **Consumption:** An authenticated consumer records one unit of a beverage at a time.
4. **Billing and payments:** A manager creates per-consumer statements when needed and records payments received outside the app.

## Acceptance criteria (definition of done)

- **Roles and access:** Login identifies the user's role. Consumers can view beverages and record or cancel their own eligible consumption; only managers can change the inventory, run billing, record payments, change the cancellation window, or cancel another user's consumption. Unauthorized requests do not change data.
- **Inventory:** Beverage names are non-empty; quantity is a non-negative integer; prices are integer cents. Image upload accepts only validated JPEG, PNG, or WebP files up to 5 MiB and 4096 × 4096 pixels. A beverage with no image is valid.
- **Consumption:** Booking a beverage stores its current unit price in cents and atomically reduces its stock by one. The manager sets one cancellation window for the group, defaulting to 15 minutes; a setting change applies to new bookings. A consumer may cancel any of their own bookings before that booking's window expires. A manager may cancel any booking at any time, with a reason recorded. Cancellation is auditable and restores stock exactly once.
- **Billing:** A manager can run billing at any time; there is no fixed weekly or monthly schedule and no payment processing. Each run creates a separate statement per consumer from not-yet-billed bookings whose cancellation windows have expired. Newer bookings (i.e., active cancellation window) remain unbilled for a later run. A booking appears on at most one active statement. Older unpaid statements remain open; the app displays each consumer's total outstanding balance. Payment entry records both the date the money actually arrived and when it was entered in the app.
- **Corrections:** Any manager can void a statement only if no payment has been recorded, providing a reason. The void is retained in the audit history and its active bookings become unbilled again. A manager cancellation after billing creates a correction on an unpaid statement; after payment it creates a credit for the consumer's next statement. Consumers cannot cancel a booking after its cancellation window expires.
- **Automated verification:** `pytest` passes. A coverage report for the core backend modules shows at least 85% coverage. `mutmut run` on consumption, inventory, and billing logic achieves at least an 80% mutation score; every surviving mutant is reviewed, and none that can change balances, permissions, stock, or cancellation behavior remains unexplained.
- **Stakeholder check:** A team-selected person acts as the beverage manager and verifies a representative per-consumer statement against an agreed example. Use historical data only if its contents and dates are reliable; otherwise, use an example dataset approved by both that person and the team. Record the sign-off and the example used.

## Edge cases and expected results

1. **No stock:** A booking at quantity zero is rejected without creating a consumption entry. If two consumers try to book the last unit concurrently, at most one succeeds and stock never becomes negative.
2. **Consumer cancels in time:** The entry is marked cancelled, excluded from billing, and stock is restored once. Repeating the cancellation has no additional effect.
3. **Consumer cancels too late:** The cancellation is rejected; neither the entry nor stock changes.
4. **Billing while a cancellation window is open:** The recent booking is omitted and remains unbilled. After its window expires, the next run includes it exactly once unless it was cancelled.
5. **Price changes after booking:** The booking and its eventual charge use the saved price, not the beverage's newer price.
6. **Manager cancels a billed booking:** An unpaid statement receives an auditable correction and stock is restored once; a paid statement creates a credit for a later statement.
7. **Statement voiding:** A statement with no payment can be voided by a manager with a reason; a statement with a recorded payment cannot be voided. Voiding never deletes its history.
8. **Payment date:** The app stores the date the payment was received separately from the date it was recorded.

## Out of scope for the MVP

- Initiating, processing, or refunding payments through an external payment service; the app records payments and credits.
- Automatically scheduled billing; each billing run is initiated manually by a beverage manager.

## Possible future extensions

Period-based consumption rankings showing who consumed the most overall or of a specific beverage (e.g., coffee or Fritz-Kola Original) per week, month, or year; ingredient-based inventory monitoring for beverages (e.g., coffee beans in kg or milk in liters); cost-based dynamic pricing; supermarket deal alerts; seasonal analytics; a payment-service integration; and the optional “payment morale” score are candidates only. These are only included in the specification when necessary, following consultation and agreement within the team; they do not constitute MVP acceptance criteria.
