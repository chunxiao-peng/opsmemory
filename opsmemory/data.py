"""Synthetic cross-border e-commerce operations knowledge base and tasks.

All data is invented for the ContextCon demo. No real store accounts, orders,
or customer data are used.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Doc:
    id: str
    title: str
    body: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Task:
    id: str
    agent: str
    prompt: str
    query: str
    expected_doc_ids: tuple[str, ...]


# A deliberately verbose knowledge base: the baseline path must carry all of
# it in context, the retrieval path should fetch only the relevant slices.
_DOCS = [
    ("rule-cross-site-lock", "Cross-site listing lock",
     "When a product document is under review on one marketplace site, edits to the same product on other sites are rejected by the backend until that review finishes. Always check review status on every site before submitting a cross-site listing change, and submit one site at a time. A successful wizard save does not guarantee acceptance; verify the validation result afterwards.",
     ("listing", "review", "cross-site")),
    ("rule-net-price", "Net price fields",
     "Marketplace back-office price fields are net of VAT. To sell at a target tax-inclusive price, divide by one plus the local VAT rate before entering the value. After changing a price, verify against the storefront or an actual order total, because list views can lag behind the saved value.",
     ("pricing", "vat", "listing")),
    ("rule-ads-stop-loss", "Advertising stop-loss",
     "For a new or zero-review product, target an advertising cost of sales of 20 to 25 percent. If a single product spends 35 percent of its selling price with no orders, pause the campaign and inspect the listing before spending more. Bids are derived from storefront price times target ACOS times expected conversion rate.",
     ("ads", "acos", "stop-loss")),
    ("rule-campaign-discount-base", "Campaign discount base",
     "Campaign discounts are calculated from the lowest customer-paid price of the last 30 days, not from the current list price. After a store-wide price increase, wait for the low-price window to roll past before expecting campaign prices to reflect the new level. Voucher subsidies additionally require the after-voucher price to beat the 30-day minimum.",
     ("campaign", "discount", "pricing")),
    ("rule-inventory-shared-pool", "Shared inventory pool",
     "All marketplace sites draw from one central warehouse pool. Campaign quantities across sites must not be added together; the first site to sell consumes the shared stock. Reserve campaign stock conservatively and reconcile available quantity before enrolling the same product on multiple sites.",
     ("inventory", "campaign", "warehouse")),
    ("rule-returns-cost", "Returns cost accounting",
     "A refund is a revenue reversal, not a loss by itself. The real loss on a returned order is the sunk cost: purchase cost, inbound freight, advertising spend, and any non-refunded fulfilment fees. Commission is reversed on refunded orders and nets to zero.",
     ("returns", "accounting", "ads")),
    ("rule-listing-images", "Listing image standard",
     "Main images must match the physical product; do not generate a hero image that differs from the real item. Localise image text for each site language, state key specifications on the image, and keep the gallery consistent in quantity and claims across variants.",
     ("listing", "images")),
    ("rule-variant-family", "Variant families",
     "To merge variants, each variant keeps its own product document with matching category and brand. The family name, family id, and family dimension must be identical across all variants, and each variant fills its own distinguishing attribute value. Submit one variant at a time and verify the storefront selector afterwards.",
     ("listing", "variants")),
    ("rule-price-sync", "Cross-site price synchronisation",
     "Changing a price on one site can synchronise converted prices to the other sites and overwrite local pricing. Record every site's original prices before a cross-site price change, then read back each site's selling price individually instead of trusting the bulk-save confirmation.",
     ("pricing", "cross-site")),
    ("rule-review-invite", "Review invitations",
     "There is no seller-to-buyer message channel for completed orders, so manual review requests are not possible. Reviews come from the platform's automatic post-delivery email. Never offer cashback or gifts in exchange for five-star reviews.",
     ("reviews", "compliance")),
    ("rule-warranty-field", "Warranty field",
     "The warranty months field defaults to zero, which means no commercial warranty is promised. Check the back-office field and the listing text before answering a buyer's warranty question; do not promise a warranty period that the listing does not state.",
     ("support", "warranty")),
    ("rule-campaign-stock-min", "Campaign minimum stock",
     "Campaign enrolment is blocked when available stock is below the campaign minimum. Products still in transit cannot be enrolled until they arrive in the warehouse; schedule a re-check after the inbound shipment lands instead of forcing enrolment.",
     ("campaign", "inventory")),
    ("rule-ads-manual-targeting", "Manual ad targeting",
     "Automatic-targeting ad campaigns cannot be converted to manual keyword targeting after creation. Manual keywords and product targeting must be chosen when the campaign is first created. Ad groups cannot be deleted, only paused.",
     ("ads", "targeting")),
    ("rule-freight-weight", "Freight and weight limits",
     "Selection hard constraints: purchase price at most 40 percent of the tax-inclusive selling price, and single-item weight at most 2 kilograms. Air freight and truck freight are priced per kilogram; oversized items destroy margin even when the purchase price looks cheap.",
     ("selection", "freight")),
    ("rule-vat-change", "Incoming VAT change",
     "A 22 percent goods VAT is expected from next year on one channel. Pricing calculations for that channel must include the expected rate, which pushes the required purchase-plus-logistics share down to about one third of the selling price for a 15 percent margin.",
     ("pricing", "vat", "selection")),
    ("rule-barcode-allocation", "Barcode allocation",
     "Every variant needs its own EAN barcode from the allocated batch. Track which codes are already used by existing products; never reuse a code assigned to another product, and request a new batch before expanding variants.",
     ("listing", "barcode", "variants")),
    ("rule-payout-currency", "Payout currency",
     "Marketplace payouts are converted from local currency to euros before reaching the seller account. Reconcile each payout period by its components: sales, fulfilment fees, advertising, commission, and shipping, rather than comparing headline totals.",
     ("accounting", "payout")),
    ("rule-listing-completeness", "Listing completeness",
     "A new listing must be built above the basic level from day one: localised images, full attributes, rich content, and a video where possible. Thin listings get almost no impressions and waste the launch window.",
     ("listing", "images", "video")),
    ("rule-category-permission", "Category permissions",
     "Category access differs per site and some categories are high-risk and closed to new sellers. Verify category permission on all three sites before sourcing a product, and check whether the product needs compliance documents such as CE or EAC marks.",
     ("selection", "compliance", "category")),
    ("rule-campaign-overlap", "Campaign overlap",
     "Discount campaigns, voucher campaigns, and platform subsidy events often exclude each other or auto-transfer enrolment between events. Never assume discounts stack; read the event terms for stacking and subsidy caps before forecasting the final customer price.",
     ("campaign", "discount", "voucher")),
    ("rule-inbound-documents", "Inbound shipment documents",
     "For warehouse inbound shipments, the freight forwarder supplies carrier, vehicle plates, entry point, transport date, and the CMR, invoice, and packing list. Upload transport information at least three working days before arrival; data accuracy remains the seller's responsibility.",
     ("inventory", "freight", "warehouse")),
    ("rule-ads-budget-cap", "Ad budget caps",
     "Clearance campaigns run under a fixed daily budget cap across all series. When a series hits its stop-loss spend without orders, pause it and reallocate only after checking the listing; do not raise bids to chase impressions on a broken listing.",
     ("ads", "budget", "stop-loss")),
    ("rule-price-display-lag", "Price display lag",
     "Offer list views can lag 60 to 100 minutes behind a saved price change. A successful save message is authoritative; do not repeatedly re-submit a price just because the list still shows the old value. Verify after an interval.",
     ("pricing", "listing")),
    ("rule-analytics-noise", "Analytics noise",
     "Beta analytics pages can return inconsistent product lists and traffic numbers between reads. Cross-check traffic figures against the product catalogue and order records before making purchasing decisions; treat traffic counts as reference only.",
     ("analytics", "selection")),
]

DOCS: list[Doc] = [Doc(i, t, b, tags) for i, t, b, tags in _DOCS]
DOCS_BY_ID = {d.id: d for d in DOCS}

TASKS: list[Task] = [
    Task("t01", "listing",
         "The HU listing for our eyelash curler is under review. Can I submit the BG image update now?",
         "product under review one site submit other site listing change rejected",
         ("rule-cross-site-lock",)),
    Task("t02", "listing",
         "I want the storefront price to be 27.99 including 20% VAT. What do I type into the back-office price field?",
         "back office price field net VAT target tax inclusive divide",
         ("rule-net-price",)),
    Task("t03", "ads",
         "A zero-review product spent 40% of its selling price on ads with no orders. Keep going or pause?",
         "zero review product ad spend percent selling price no orders pause stop loss",
         ("rule-ads-stop-loss",)),
    Task("t04", "campaign",
         "We raised all prices 10% last week. Why is the campaign discount still calculated from the old low price?",
         "campaign discount lowest price last 30 days after price increase",
         ("rule-campaign-discount-base",)),
    Task("t05", "campaign",
         "Stock is 28 units. Can I enrol 28 units in the RO campaign and another 28 in the BG campaign?",
         "shared warehouse pool campaign quantities sites stock enrol",
         ("rule-inventory-shared-pool",)),
    Task("t06", "ads",
         "Two units came back damaged and were refunded. What exactly did we lose?",
         "refund revenue reversal loss sunk cost purchase freight advertising",
         ("rule-returns-cost",)),
    Task("t07", "listing",
         "Can I generate a nicer hero image that looks slightly different from the real product?",
         "main image match physical product generate hero image localise",
         ("rule-listing-images",)),
    Task("t08", "listing",
         "How do I merge the two colour variants so the storefront shows a selector?",
         "merge variants family name family id dimension identical selector",
         ("rule-variant-family",)),
    Task("t09", "campaign",
         "After I raised the RO price, the BG price jumped far more than 10%. What happened and what do I check?",
         "price change synchronise other sites overwrite local pricing read back",
         ("rule-price-sync",)),
    Task("t10", "ads",
         "The automatic campaign is running. How do I switch it to manual keyword targeting?",
         "automatic targeting campaign convert manual keyword targeting creation",
         ("rule-ads-manual-targeting",)),
]

# Shared-memory scenario: the Ads agent learns a decision, the Campaign agent
# must reuse it in a fresh session without being re-told.
SHARED_MEMORY_SEED = (
    "Decision by Ads Agent (2026-12-23): clearance series for synthetic SKUs A, B, and C are capped at 8 credits/day total; any series spending 30-40 credits with no orders gets paused and its listing "
    "checked before any budget increase."
)
SHARED_MEMORY_QUESTION = (
    "Campaign Agent, fresh session: the clearance products are enrolled in the "
    "January sale. What ad budget cap and pause rule did we agree?"
)
