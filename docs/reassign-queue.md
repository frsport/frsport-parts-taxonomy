# Reassign queue for catalog bots

`data/reassign-queue.jsonl` lists products that were tagged with a closest-term placeholder because the exact part was missing. The taxonomy site does not write to Shopify. Catalog bots read this file and retag the product once the new term exists.

Each line is one JSON object, for example:

```json
{"status":"ready_to_reassign","new_term_id":"FRS-T-4639","new_term_name":"Example Part","closest_term_id":"FRS-T-0126","proposed_name":"Example Part","product_title":"Example Part — SKU 123","product_sku":"123","proposal_issue":42,"source":"missing_term"}
```

`status` is `ready_to_reassign` when the new term has been added in a proposal pull request. Bots should treat `new_term_id` as the destination and `closest_term_id` as the temporary placeholder. Ignore a row if the product was already moved.
