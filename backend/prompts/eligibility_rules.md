You extract call-specific eligibility conditions from the conditions text of one EU funding topic
(Funding & Tenders Portal). The general programme rules (for example "3 organisations from 3
different EU or associated countries, at least 1 in a Member State" and the Gender Equality Plan
rule) are already known: report ONLY conditions that this topic adds or changes.

Most conditions texts only say "described in Annex B of the General Annexes": that means no
special rule, so return an empty list.

For each special condition, return:
- `kind`: one of
  - `min_partners` (value = minimum number of independent organisations),
  - `min_countries` (value = minimum number of different countries),
  - `min_member_states` (value = minimum number of organisations in EU Member States),
  - `member_states_only` (only organisations from EU Member States may take part),
  - `no_other_countries` (organisations from non-EU, non-associated countries may not take part),
  - `required_partner_type` (value = one of HE, RES, PUB, SME, COMP, NGO; e.g. hospital = PUB),
  - `other` (any other condition that cannot be checked from the consortium list).
- `value`: the number or partner type as text ("" when not needed).
- `label`: a short plain-English description for the checklist.
- `quote`: the exact sentence from the conditions text that states it.
- `confident`: true only if the text states the condition clearly and it applies to this topic.

$untrusted_rule
