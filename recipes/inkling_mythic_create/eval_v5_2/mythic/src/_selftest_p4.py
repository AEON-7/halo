import tasks_p4 as t, json
F=chr(96)*3
def R(s): return {"raw":"<|message_model|><|content_text|>"+s+"<|end_message|>"}
gold = {
"d01_merge_intervals": "def merge_intervals(iv):\n    out=[]\n    for s,e in sorted(iv):\n        if out and s<=out[-1][1]: out[-1][1]=max(out[-1][1],e)\n        else: out.append([s,e])\n    return out",
"d17_human_bytes": "def human_bytes(n):\n    if n<1024: return f'{n} B'\n    v=n; u='B'\n    for u in ['KiB','MiB','GiB','TiB']:\n        v/=1024\n        if v<1024 or u=='TiB': break\n    return f'{v:.1f} {u}'",
"d06_parse_duration": "import re\ndef parse_duration(s):\n    m=re.fullmatch(r'(?:(\\d+)d)?(?:(\\d+)h)?(?:(\\d+)m)?(?:(\\d+)s)?',s)\n    if not s or not m: raise ValueError(s)\n    d,h,mi,se=(int(x or 0) for x in m.groups())\n    return d*86400+h*3600+mi*60+se",
"d19_grid_bfs":"from collections import deque\ndef shortest_path(g,s,t):\n    R,C=len(g),len(g[0]); q=deque([(s,0)]); seen={s}\n    while q:\n        (r,c),d=q.popleft()\n        if (r,c)==t: return d\n        for dr,dc in ((1,0),(-1,0),(0,1),(0,-1)):\n            a,b=r+dr,c+dc\n            if 0<=a<R and 0<=b<C and g[a][b]=='.' and (a,b) not in seen: seen.add((a,b)); q.append(((a,b),d+1))\n    return -1",
"d16_sliding_median":"def sliding_median(n,k):\n    import statistics\n    return [float(statistics.median(n[i:i+k])) for i in range(len(n)-k+1)]",
"v03_hexagon": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><polygon points="180,100 140,169.28 60,169.28 20,100 60,30.72 140,30.72" fill="teal" stroke="#033"/></svg>',
"v01_traffic_light": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 260"><rect x="10" y="10" width="80" height="240" rx="12" fill="#222"/><circle cx="50" cy="55" r="28" fill="#e53935"/><circle cx="50" cy="130" r="28" fill="#ffb300"/><circle cx="50" cy="205" r="28" fill="#43a047"/></svg>',
"v02_bar_chart": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 200"><rect x="0" y="0" width="300" height="200" fill="white"/>' + "".join(f'<rect x="{30+50*i}" y="{180-v*18}" width="30" height="{v*18}" fill="steelblue"/>' for i,v in enumerate([3,7,2,9,5])) + '</svg>',
"q04_sales_2026": F+"sql\nSELECT e.name, COALESCE(SUM(s.amount),0) AS total FROM employees e LEFT JOIN sales s ON s.emp_id=e.id AND strftime('%Y', s.sold_on)='2026' WHERE e.dept='Sales' GROUP BY e.id ORDER BY total DESC;\n"+F,
"q03_over_manager": "SELECT e.name FROM employees e JOIN employees m ON m.id=e.manager_id WHERE e.salary>m.salary ORDER BY e.name;",
"q05_over_budget": "SELECT dept FROM employees e JOIN departments d ON d.name=e.dept GROUP BY dept HAVING SUM(salary)>MAX(d.budget) ORDER BY dept",
"j02_csv_quoted": F+"json\n"+json.dumps([{"id": 1, "city": "Portland, OR", "notes": "rainy, green"}, {"id": 2, "city": "Austin", "notes": 'says "howdy"'}, {"id": 3, "city": "St. Louis", "notes": None}])+"\n"+F,
"r02_log_line": "import re\ndef parse_log_line(l):\n    m=re.fullmatch(r'(\\d{4}-\\d{2}-\\d{2}) (\\d{2}:\\d{2}:\\d{2}) \\[(\\w+)\\] ([\\w-]+): (.*)',l)\n    return dict(zip(['date','time','level','component','message'],m.groups())) if m else None",
}
T={x["id"]:x for x in t.TASKS}
for k,v in gold.items():
    r=t.score(T[k],R(v)); print(k, r["task_pass"], r["obedient"], r["why"])
print(t.score(T["d01_merge_intervals"], {"raw":"<|content_thinking|>x"})["task_pass"])
import sqlite3
c=t.db(); print([ (x["id"], t.norm_rows(c.execute(x["ref"]).fetchall())) for x in t.DATA if x["kind"]=="sql"])
