"use client";

/**
 * Biểu đồ so sánh mô hình cho trang Lab (U5, câu hỏi 10). SVG viết tay, không thêm thư viện.
 *
 * Màu theo vai trò, không theo thứ hạng: đề xuất v2 = xanh (series-1), gSASRec = cam (series-2),
 * SASRec gốc = xanh ngọc (series-3), mọi mô hình khác = xám. Ba màu này đã qua bộ kiểm tra
 * dataviz (validate_palette.js, nền tối #222, so mọi cặp): CVD ΔE ≥ 9.4, thị giác thường ΔE ≥ 20.9.
 * Mỗi điểm/cột luôn có nhãn chữ bên cạnh nên không phụ thuộc vào màu.
 */

import { useRef, useState } from "react";
import type { Experiments } from "@/lib/types";

export const SHORT: Record<string, string> = {
  proposed_v2: "Đề xuất v2", gsasrec: "gSASRec", sasrec: "SASRec gốc", proposed: "Đề xuất v1",
  esasrec: "eSASRec", cl4srec: "CL4SRec", xsimgcl: "XSimGCL", sasrec_ss: "Ablation 2 · +softmax",
  sasrec_ss_content: "Ablation 3 · +nội dung", sasrec_ss_content_cl: "Ablation 3 + CL",
};
const COLOR: Record<string, string> = { proposed_v2: "var(--s1)", gsasrec: "var(--s2)", sasrec: "var(--s3)" };
const colorOf = (n: string) => COLOR[n] ?? "var(--s-other)";
const f4 = (x: number) => x.toFixed(4).replace(".", ",");
const f3 = (x: number) => x.toFixed(3).replace(".", ",");

/* ------------------------------------------------------------------ tooltip dùng chung */
type Tip = { x: number; y: number; body: React.ReactNode; flip?: boolean } | null;
function useTip() {
  const box = useRef<HTMLDivElement>(null);
  const [tip, setTip] = useState<Tip>(null);
  const on = (body: React.ReactNode) => ({
    onMouseMove: (e: React.MouseEvent) => {
      const r = box.current?.getBoundingClientRect();
      if (r) setTip({ x: e.clientX - r.left, y: e.clientY - r.top, body, flip: e.clientX - r.left > r.width * 0.55 });
    },
    onMouseLeave: () => setTip(null),
  });
  const layer = tip && (
    <div className={`viz-tip ${tip.flip ? "flip" : ""}`} style={{ left: tip.x, top: tip.y }} role="status">{tip.body}</div>
  );
  return { box, on, layer };
}

function Figure({ title, note, children }: { title: string; note?: React.ReactNode; children: React.ReactNode }) {
  return (
    <figure className="viz">
      <figcaption><h3>{title}</h3>{note && <p>{note}</p>}</figcaption>
      {children}
    </figure>
  );
}

/* ------------------------------------------------------------------ 1. NDCG@10 có thanh sai số */
export function NdcgBars({ e, names }: { e: Experiments; names: string[] }) {
  const { box, on, layer } = useTip();
  const rows = [...names].sort((a, b) => e.models[b]["ndcg@10"][0] - e.models[a]["ndcg@10"][0]);
  const refs = Object.entries(e.reference);
  const W = 640, L = 150, R = 70, rowH = 26, top = 34;
  const H = top + rows.length * rowH + 28;
  const max = Math.max(...rows.map((n) => e.models[n]["ndcg@10"][0] + e.models[n]["ndcg@10"][1])) * 1.08;
  const x = (v: number) => L + (v / max) * (W - L - R);
  const ticks = [0, 0.01, 0.02, 0.03, 0.04].filter((t) => t <= max);
  return (
    <Figure title="Độ chính xác: đề xuất v2 ngang gSASRec, vượt các mô hình còn lại"
      note={<>NDCG@10 trên tập test, trung bình 3 seed, thanh mảnh = ± 1 độ lệch chuẩn. Đường đứt = mốc không học (độ phổ biến).
        {e.significance_v2 && <> v2 − gSASRec = {e.significance_v2.mean_diff >= 0 ? "+" : ""}{f4(e.significance_v2.mean_diff)}, p = {f3(e.significance_v2.p)}: chưa khác có ý nghĩa.</>}</>}>
      <div className="viz-box" ref={box}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Biểu đồ cột ngang NDCG@10 theo mô hình">
          {ticks.map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={top - 4} y2={H - 24} className="grid" />
              <text x={x(t)} y={H - 8} className="axis" textAnchor="middle">{f3(t)}</text>
            </g>
          ))}
          {refs.map(([name, r], i) => (
            <g key={name} {...on(<><b>{name}</b><br />NDCG@10 {f4(r["ndcg@10"])}</>)}>
              <line x1={x(r["ndcg@10"])} x2={x(r["ndcg@10"])} y1={top - 4} y2={H - 24} className="ref" />
              <line x1={x(r["ndcg@10"])} x2={x(r["ndcg@10"])} y1={top - 4} y2={H - 24} className="hit" />
              <text x={x(r["ndcg@10"])} y={top - 10 - (1 - i) * 12} textAnchor={i === 0 ? "end" : "start"} className="axis small">{i === 0 ? "phổ biến (toàn bộ)" : "phổ biến 365 ngày"}</text>
            </g>
          ))}
          {rows.map((n, i) => {
            const [m, s] = e.models[n]["ndcg@10"];
            const y = top + i * rowH;
            const w = x(m) - L, h = 16, rr = 4;
            const strong = n in COLOR;
            return (
              <g key={n} {...on(<><b>{SHORT[n] ?? n}</b><br />NDCG@10 {f4(m)} ± {f4(s)}<br /><span className="dim">{e.labels[n] ?? ""}</span></>)}>
                <rect x={0} y={y} width={W} height={rowH} className="hit" />
                <text x={L - 8} y={y + h - 3} textAnchor="end" className={`lbl ${strong ? "strong" : ""}`}>{SHORT[n] ?? n}</text>
                <path d={`M${L},${y} h${w - rr} a${rr},${rr} 0 0 1 ${rr},${rr} v${h - 2 * rr} a${rr},${rr} 0 0 1 -${rr},${rr} h-${w - rr} z`}
                  fill={colorOf(n)} />
                <line x1={x(m - s)} x2={x(m + s)} y1={y + h / 2} y2={y + h / 2} className="err" />
                <line x1={x(m - s)} x2={x(m - s)} y1={y + 4} y2={y + h - 4} className="err" />
                <line x1={x(m + s)} x2={x(m + s)} y1={y + 4} y2={y + h - 4} className="err" />
                <text x={x(m + s) + 6} y={y + h - 3} className="val">{f4(m)}</text>
              </g>
            );
          })}
        </svg>
        {layer}
      </div>
    </Figure>
  );
}

/* ------------------------------------------------------------------ 2. Độ phủ so với độ chính xác */
export function CoverageScatter({ e, names }: { e: Experiments; names: string[] }) {
  const { box, on, layer } = useTip();
  const W = 640, H = 340, L = 64, R = 24, T = 16, B = 44;
  const pts = names.map((n) => ({ n, cx: e.models[n]["coverage@10"][0], cy: e.models[n]["ndcg@10"][0] }));
  const refs = Object.entries(e.reference).map(([n, r]) => ({ n, cx: r["coverage@10"], cy: r["ndcg@10"] }));
  const xMax = 0.3, yMax = 0.05;
  const x = (v: number) => L + (v / xMax) * (W - L - R);
  const y = (v: number) => T + (1 - v / yMax) * (H - T - B);
  // nhãn: đặt bên phải điểm, riêng vài điểm sát nhau thì đặt sang trái / lệch dọc để không chồng chữ
  const place: Record<string, [number, number, "start" | "end" | "middle"]> = {
    sasrec_ss_content: [-9, 4, "end"], sasrec: [9, -6, "start"], cl4srec: [9, 12, "start"], esasrec: [0, -10, "middle"],
    sasrec_ss: [9, 16, "start"], xsimgcl: [9, -4, "start"], proposed_v2: [-10, -10, "end"],
  };
  return (
    <Figure title="Độ phủ: v2 giữ độ chính xác mà gợi ý được nhiều phim khác nhau hơn hẳn"
      note="Mỗi chấm là một mô hình. Trục ngang = tỉ lệ danh mục xuất hiện trong top-10 của ít nhất một người dùng; trục dọc = NDCG@10. Góc trên bên phải là tốt nhất.">
      <div className="viz-box" ref={box}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Biểu đồ phân tán độ phủ và NDCG@10">
          {[0, 0.01, 0.02, 0.03, 0.04, 0.05].map((t) => (
            <g key={t}><line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="grid" />
              <text x={L - 8} y={y(t) + 4} textAnchor="end" className="axis">{f3(t)}</text></g>
          ))}
          {[0, 0.1, 0.2, 0.3].map((t) => (
            <text key={t} x={x(t)} y={H - B + 18} textAnchor="middle" className="axis">{t.toFixed(1).replace(".", ",")}</text>
          ))}
          <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="axis">Độ phủ danh mục@10 →</text>
          <text x={12} y={T + (H - T - B) / 2} textAnchor="middle" className="axis" transform={`rotate(-90 12 ${T + (H - T - B) / 2})`}>NDCG@10 →</text>
          {refs.map((p, i) => (
            <g key={p.n} {...on(<><b>{p.n}</b><br />độ phủ {f3(p.cx)} · NDCG@10 {f4(p.cy)}</>)}>
              <circle cx={x(p.cx)} cy={y(p.cy)} r={5} className="refdot" />
              <circle cx={x(p.cx)} cy={y(p.cy)} r={12} className="hit" />
              {i === 0 && <text x={x(p.cx) - 6} y={y(p.cy) + 20} className="axis small">mốc độ phổ biến</text>}
            </g>
          ))}
          {pts.sort((a, b) => Number(a.n in COLOR) - Number(b.n in COLOR)).map((p) => {
            const [dx, dy, anchor] = place[p.n] ?? [9, 4, "start"];
            const strong = p.n in COLOR;
            return (
              <g key={p.n} {...on(<><b>{SHORT[p.n] ?? p.n}</b><br />độ phủ {f3(p.cx)} · NDCG@10 {f4(p.cy)}</>)}>
                <circle cx={x(p.cx)} cy={y(p.cy)} r={strong ? 6 : 4.5} fill={colorOf(p.n)} className="dot" />
                <circle cx={x(p.cx)} cy={y(p.cy)} r={12} className="hit" />
                <text x={x(p.cx) + dx} y={y(p.cy) + dy} textAnchor={anchor} className={`lbl ${strong ? "strong" : ""}`}>{SHORT[p.n] ?? p.n}</text>
              </g>
            );
          })}
        </svg>
        {layer}
      </div>
    </Figure>
  );
}

/* ------------------------------------------------------------------ 3. Theo độ dài lịch sử */
export function HistoryLines({ e }: { e: Experiments }) {
  const { box, on, layer } = useTip();
  const series = ["proposed_v2", "gsasrec", "sasrec"].filter((n) => e.models[n]);
  const popEntry = Object.entries(e.reference).find(([n]) => n.includes("365"));
  const buckets = Object.keys(e.models[series[0]].by_history_len);
  // tham chiếu lưu dạng {n, "ndcg@10"} theo từng nhóm; mô hình lưu số
  type Cell = number | { n: number; "ndcg@10": number };
  const popRaw = popEntry?.[1].by_history_len as unknown as Record<string, Cell> | undefined;
  const pop = popRaw && buckets.map((b) => { const c = popRaw[b]; return typeof c === "number" ? c : c["ndcg@10"]; });
  const counts = popRaw && buckets.map((b) => { const c = popRaw[b]; return typeof c === "number" ? null : c.n; });
  const W = 640, H = 310, L = 56, R = 130, T = 16, B = 50;
  const all = [...series.flatMap((n) => Object.values(e.models[n].by_history_len)), ...(pop ?? [])];
  const yMax = Math.ceil(Math.max(...all) * 100 + 0.5) / 100;
  const x = (i: number) => L + (i / (buckets.length - 1)) * (W - L - R);
  const y = (v: number) => T + (1 - v / yMax) * (H - T - B);
  const line = (vals: number[]) => vals.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join(" ");
  const ticks = Array.from({ length: Math.round(yMax / 0.02) + 1 }, (_, i) => i * 0.02).filter((t) => t <= yMax + 1e-9);
  const last = buckets.length - 1;
  // nhãn cuối đường: dàn dọc cho khỏi đè nhau
  const ends = series.map((n) => ({ n, v: e.models[n].by_history_len[buckets[last]] })).sort((a, b) => b.v - a.v);
  const lys: number[] = [];
  ends.forEach((d, i) => lys.push(Math.max(y(d.v) + 4, i ? lys[i - 1] + 14 : -Infinity)));
  return (
    <Figure title="Theo độ dài lịch sử: từ 6 phim trở lên mô hình vượt xa độ phổ biến; dưới 6 phim thì chưa"
      note={<>NDCG@10 tách theo số phim trong lịch sử trước mốc test; số dưới trục = số người dùng của nhóm. Nhóm 1–5 phim chỉ có {counts?.[0] ?? "ít"} ca, ở đó gợi ý theo độ phổ biến
        (đường đứt) còn cao hơn mô hình — đây là lý do app dùng &quot;Thịnh hành&quot; khi người dùng có dưới 5 tương tác.</>}>
      <div className="viz-legend">
        {series.map((n) => <span key={n}><i style={{ background: colorOf(n) }} />{SHORT[n]}</span>)}
        {pop && <span><i className="dash" />Phổ biến 365 ngày</span>}
      </div>
      <div className="viz-box" ref={box}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Biểu đồ đường NDCG@10 theo độ dài lịch sử">
          {ticks.map((t) => (
            <g key={t}><line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="grid" />
              <text x={L - 8} y={y(t) + 4} textAnchor="end" className="axis">{f3(t)}</text></g>
          ))}
          {buckets.map((b, i) => (
            <text key={b} x={x(i)} y={H - B + 18} textAnchor="middle" className="axis">{b} phim
              {counts?.[i] != null && <tspan x={x(i)} dy={13} className="small">{counts[i]} người</tspan>}
            </text>
          ))}
          {pop && <path d={line(pop)} className="refline" />}
          {pop?.map((v, i) => (
            <g key={i} {...on(<><b>Phổ biến 365 ngày</b> · {buckets[i]} phim<br />NDCG@10 {f4(v)}</>)}>
              <circle cx={x(i)} cy={y(v)} r={10} className="hit" />
            </g>
          ))}
          {series.map((n) => {
            const vals = buckets.map((b) => e.models[n].by_history_len[b]);
            return (
              <g key={n}>
                <path d={line(vals)} fill="none" stroke={colorOf(n)} strokeWidth={2} />
                {vals.map((v, i) => (
                  <g key={i} {...on(<><b>{SHORT[n]}</b> · {buckets[i]} phim<br />NDCG@10 {f4(v)}</>)}>
                    <circle cx={x(i)} cy={y(v)} r={4} fill={colorOf(n)} className="dot" />
                    <circle cx={x(i)} cy={y(v)} r={12} className="hit" />
                  </g>
                ))}
              </g>
            );
          })}
          {ends.map((d, i) => (
            <text key={d.n} x={x(last) + 10} y={lys[i]} className="lbl strong">{SHORT[d.n]} {f3(d.v)}</text>
          ))}
        </svg>
        {layer}
      </div>
    </Figure>
  );
}

/* ------------------------------------------------------------------ 4. Xếp hạng lại: trước → sau */
export function RerankDumbbell({ e, names }: { e: Experiments; names: string[] }) {
  const { box, on, layer } = useTip();
  const rr = e.rerank ?? {};
  const rows = names.filter((n) => rr[n]).sort((a, b) => rr[b].test_rerank - rr[a].test_rerank);
  if (!rows.length) return null;
  const W = 640, L = 150, R = 60, rowH = 24, top = 8;
  const H = top + rows.length * rowH + 28;
  const max = Math.max(...rows.map((n) => rr[n].test_rerank)) * 1.1;
  const x = (v: number) => L + (v / max) * (W - L - R);
  return (
    <Figure title="Xếp hạng lại theo độ phổ biến gần đây nâng mọi mô hình; v2 cao nhất sau khi xếp lại"
      note={<>Chấm rỗng = trước, chấm đặc = sau khi cộng điểm độ phổ biến N ngày gần nhất (N, w chọn trên validation). Cái giá: độ phủ của v2 giảm từ 0,272 xuống 0,047.</>}>
      <div className="viz-box" ref={box}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="NDCG@10 trước và sau xếp hạng lại">
          {[0, 0.02, 0.04].map((t) => (
            <g key={t}><line x1={x(t)} x2={x(t)} y1={top - 4} y2={H - 24} className="grid" />
              <text x={x(t)} y={H - 8} textAnchor="middle" className="axis">{f3(t)}</text></g>
          ))}
          {rows.map((n, i) => {
            const r = rr[n], cy = top + i * rowH + 9, strong = n in COLOR;
            return (
              <g key={n} {...on(<><b>{SHORT[n] ?? n}</b><br />test {f4(r.test_base)} → {f4(r.test_rerank)}<br />{r.days} ngày, w = {r.w} · {r.seeds.length} seed</>)}>
                <rect x={0} y={cy - 12} width={W} height={rowH} className="hit" />
                <text x={L - 8} y={cy + 4} textAnchor="end" className={`lbl ${strong ? "strong" : ""}`}>{SHORT[n] ?? n}</text>
                <line x1={x(r.test_base)} x2={x(r.test_rerank)} y1={cy} y2={cy} stroke={colorOf(n)} strokeWidth={2} opacity={0.6} />
                <circle cx={x(r.test_base)} cy={cy} r={4.5} className="hollow" stroke={colorOf(n)} />
                <circle cx={x(r.test_rerank)} cy={cy} r={5} fill={colorOf(n)} className="dot" />
                <text x={x(r.test_rerank) + 9} y={cy + 4} className="val">{f4(r.test_rerank)}</text>
              </g>
            );
          })}
        </svg>
        {layer}
      </div>
    </Figure>
  );
}
