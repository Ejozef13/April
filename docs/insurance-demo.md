# Insurance knowledge demonstration

Run `april demo`. Everything is synthetic. The [eight examples](../reports/insurance.json) represent a single intake operator. The same pre-index exclusion policy applies to all callers. There is no user identity or tenant directory.

| Example | Observable behavior |
|---|---|
| Standard policy exclusions | Select the standard form excerpt |
| Claims intake | Locate policy number, incident date and loss description |
| Underwriting | Return guidelines for roof age and inspection date |
| Compare forms | Select one excerpt from each form |
| Internal escalation | Locate a supervisor referral procedure |
| Restricted reserves | Exclude the file during indexing and reject the request |
| Lunar weather | Return insufficient evidence for a human to resolve |
| Claim status | Locate the intake desk FAQ |

The six answerable requests selected all seven expected passage references. Both negative examples abstained. Three fixed key-value records passed typed extraction for nine fields. Parsing uses deterministic Pydantic validation, with no OCR or free-form claim understanding. Invalid input is exercised separately in the security checks. These fixtures cannot estimate production accuracy. The demo makes no coverage, pricing, underwriting or claim decisions.
