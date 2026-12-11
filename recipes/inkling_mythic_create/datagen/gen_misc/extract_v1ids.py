import json
ids=[json.loads(l)["id"].replace("law-tax-","") for l in open("/home/albert/halo_data/store/law_tax/built/mimo_taxcourt_taxpayer_advocacy_v1.jsonl")]
open("/tmp/v1_tax_ids.txt","w").write("\n".join(ids))
print("v1 ids",len(ids))
