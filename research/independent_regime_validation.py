#!/usr/bin/env python3
"""Single frozen independent replay of REGIME_ADAPTIVE; no parameter search."""
import argparse, csv, json, os
from datetime import datetime, timezone
from six_strategy_comparison import load_universe, cross_section_ranks, simulate, summarize

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--data",default="independent-regime-data")
    ap.add_argument("--out",default="independent-regime-results")
    a=ap.parse_args(); os.makedirs(a.out,exist_ok=True)
    data,start,end=load_universe(a.data)
    cross={tf:cross_section_ranks(data,tf) for tf in ("1H","4H")}
    result=simulate("REGIME_ADAPTIVE",data,cross,start,end,"INDEPENDENT_2024_2025")
    metrics=summarize(result)
    n=metrics["closed_trades"]; pf=metrics["profit_factor"]; exp=metrics["expectancy_R"]
    if n<100: status="INCONCLUSIVE_LOW_SAMPLE"
    elif exp is None or exp<=0 or pf is None or pf=="INF" or pf<=1.10: status="REJECTED"
    else: status="NEEDS_MANUAL_STABILITY_REVIEW"
    groups={}
    for t in result["trades"]:
        k=f"{t['symbol']}|{t['timeframe']}|{t['direction']}"
        g=groups.setdefault(k,{"trades":0,"net_pnl_usdt":0.0,"net_R":0.0})
        g["trades"]+=1; g["net_pnl_usdt"]+=t["net_pnl_usdt"]; g["net_R"]+=t["net_R"]
    for g in groups.values():
        g["net_pnl_usdt"]=round(g["net_pnl_usdt"],4); g["net_R"]=round(g["net_R"],4)
    report={"candidate":"REGIME_ADAPTIVE","status":status,"frozen_spec":"research/SIX_STRATEGY_COMPARISON_SPEC.md",
            "period_start_utc":datetime.fromtimestamp(start/1000,timezone.utc).isoformat(),
            "period_end_utc_exclusive":datetime.fromtimestamp(end/1000,timezone.utc).isoformat(),
            "market":"OKX USDT perpetual swaps","mode":"INDEPENDENT_HISTORICAL_REPLAY_NO_ORDERS",
            "metrics":metrics,"per_symbol_timeframe_direction":groups,
            "note":"This period is non-overlapping with the 2025-11-28 to 2026-11-28 comparison. It has been used in unrelated historical research elsewhere in the project; it is independent for this frozen candidate, not pristine project-wide data."}
    with open(os.path.join(a.out,"independent_regime_report.json"),"w",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    if result["trades"]:
        with open(os.path.join(a.out,"independent_regime_trades.csv"),"w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(result["trades"][0].keys())); w.writeheader(); w.writerows(result["trades"])
    lines=["# Independent validation — REGIME_ADAPTIVE","",f"Status: **{status}**","",
           f"Period: {report['period_start_utc']} to {report['period_end_utc_exclusive']} UTC","",
           f"Closed trades: {n}",f"Net R: {metrics['net_R']}",f"Expectancy R: {exp}",
           f"Profit factor: {pf}",f"Max drawdown: {metrics['max_drawdown_pct']}%",
           metrics["balance_line_ru"],"","No parameter changes or additional candidates are allowed in this validation."]
    with open(os.path.join(a.out,"independent_regime_report.md"),"w",encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(json.dumps({"status":status,"closed_trades":n,"net_R":metrics["net_R"],"PF":pf,
                      "balance":metrics["balance_line_ru"]},ensure_ascii=False),flush=True)

if __name__=="__main__": main()
