# Confirmation call script (Bangla, ~20 seconds)

"আসসালামু আলাইকুম, [shop] থেকে বলছি। আপনি [product] অর্ডার করেছেন, সর্বমোট
[total] টাকা ক্যাশ অন ডেলিভারি। ঠিকানাটা হলো [address], [district] — ঠিক আছে তো?
ডেলিভারির সময় ফোনটা কাছে রাখবেন, রাইডার কল দেবেন।"

If unreachable twice: mark `confirmation=unreachable`, re-screen, and hold
the parcel instead of booking the courier. If the customer declines, mark
`confirmation=refused` — a cancelled order costs almost nothing; a returned
parcel costs charges both ways.
