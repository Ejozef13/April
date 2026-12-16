"""Portable reports from immutable April run records."""

import csv
import html
import json
from pathlib import Path


def chart(path, series, xlabel, ylabel):
    colors = [
        "#087953",
        "#8553c5",
        "#b95115",
        "#2166ab",
        "#952964",
        "#656515",
        "#111827",
    ]
    xmax = max(1, max(x for points in series.values() for x, y in points))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 350" font-family="sans-serif" font-size="13" fill="#133127"><rect width="740" height="350" fill="#f8fcf9"/>',
        f'<text x="54" y="25" font-weight="bold">{ylabel}</text><text x="254" y="338">{xlabel}</text>',
    ]
    for n in range(6):
        y = 295 - 50 * n
        svg.append(
            f'<path d="M55 {y}H535" stroke="#dce6df"/><text x="16" y="{y + 4}">{n / 5:.1f}</text><text x="{51 + 96 * n}" y="315">{xmax * n / 5:.2g}</text>'
        )
    for i, (label, points) in enumerate(series.items()):
        color = colors[i % len(colors)]
        pts = [(55 + 480 * x / xmax, 295 - 250 * y) for x, y in points]
        coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        svg.append(
            f'<polyline stroke="{color}" stroke-width="2" fill="none" points="{coords}"/><text x="560" y="{60 + i * 28}" fill="{color}">{html.escape(label)}</text>'
        )
        for x, y in pts:
            svg.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 + i}" fill="none" stroke-width="2" stroke="{color}"/>'
            )
    path.write_text("".join(svg) + "</svg>")


def render(output):
    generated = []
    for file in sorted(Path(output).glob("*.json")):
        run = json.loads(file.read_text())
        if not isinstance(run, dict):
            continue
        r = run.get("result", {})
        if "modes" not in r:
            continue
        dest = file.with_suffix("")
        if dest.exists():
            continue
        dest.mkdir()
        modes = r["modes"]
        keys = [
            "recall@1",
            "recall@5",
            "recall@10",
            "recall@20",
            "mrr",
            "ndcg@5",
            "p50_ms",
            "p95_ms",
            "p99_ms",
            "delta_recall5",
            "relative",
        ]
        rows = [["method", *keys]] + [
            [name, *[round(m[k], 4) for k in keys]] for name, m in modes.items()
        ]
        with (dest / "metrics.csv").open("w") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
        md = [
            f"# April retrieval · {r['dataset']}",
            f"{r['splits']['test']} held-out queries · {r['index']['chunks']} passages · {run['experiment']['arch']} · warm latency in milliseconds.",
            "",
        ]
        for i, row in enumerate(rows):
            md.append("| " + " | ".join(map(str, row)) + " |")
            if i == 0:
                md.append("|" + "---|" * len(row))
        plots = [
            (
                "recall",
                "K",
                "Recall",
                lambda m: [(k, m[f"recall@{k}"]) for k in (1, 5, 10, 20)],
            ),
            ("ranking", "MRR", "NDCG@5", lambda m: [(m["mrr"], m["ndcg@5"])]),
            (
                "latency",
                "P95 latency (ms)",
                "Recall@5",
                lambda m: [(m["p95_ms"], m["recall@5"])],
            ),
            (
                "risk",
                "Coverage",
                "Evidence selection risk",
                lambda m: [
                    (x["coverage"], x["selective_risk"])
                    for x in m["curve"]
                    if x["selective_risk"] is not None
                ],
            ),
        ]
        if r["dataset"] == "synthetic":
            plots.append(
                (
                    "precision",
                    "Answerability recall",
                    "Answerability precision",
                    lambda m: [
                        (x["recall"], x["precision"])
                        for x in m["curve"]
                        if x["precision"] is not None
                    ],
                )
            )
        for name, x, y, points in plots:
            chart(
                dest / (name + ".svg"),
                {label: points(m) for label, m in modes.items()},
                x,
                y,
            )
            md.extend(["", f"![{y} vs {x}]({name}.svg)"])
        (dest / "summary.md").write_text("\n".join(md) + "\n")
        (dest / "index.html").write_text(
            '<!doctype html><meta charset="utf-8"><title>April retrieval</title><style>body{max-width:1000px;margin:auto;font:16px system-ui;color:#123d31}td{padding:6px}img{width:48%}table{font-size:13px}</style><h1>'
            + html.escape(md[0][2:])
            + "</h1><p>"
            + html.escape(md[1])
            + "</p><table>"
            + "".join(
                "<tr>"
                + "".join("<td>" + html.escape(str(v)) + "</td>" for v in row)
                + "</tr>"
                for row in rows
            )
            + "</table>"
            + "".join(f'<img src="{name}.svg" alt="{y}">' for name, x, y, _ in plots)
        )
        generated.append(str(dest))
    return {"generated": generated}
