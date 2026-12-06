"use client";

import Image from "next/image";
import Link from "next/link";
import { Row } from "@/components/movie-card";
import { hue } from "@/components/poster";
import { Guard, useAuth, useToast } from "@/components/providers";
import { api, useApi } from "@/lib/api";
import { rememberSource } from "@/lib/events";
import { displayTitle, gvi } from "@/lib/genres";
import type { HomeRecs, RecItem, RecRow } from "@/lib/types";

// Thứ tự hàng (docs/phan_tich_ui_netflix.md mục 2.2): gợi ý riêng trước, rồi các hàng "Vì bạn đã xem",
// rồi thể loại bạn chọn; thịnh hành và mới thêm xuống cuối. Trong mỗi hàng giữ nguyên thứ tự điểm của mô hình.
const ORDER: Record<RecRow["kind"], number> = { for_you: 0, because: 1, genre: 2, trending: 3, new: 4 };

const rowMore = (r: RecRow) =>
  r.kind === "genre" ? `/search?genre=${encodeURIComponent(r.title)}&sort=rel`
    : r.kind === "trending" ? "/search?sort=pop" : "/search?sort=rel";

// Tiêu đề hàng nói thẳng lý do, không phụ đề chung chung (mục 2.3)
function titleOf(r: RecRow, name: string, cold: boolean): string {
  switch (r.kind) {
    case "for_you": return `Gợi ý hàng đầu cho ${name}`;
    case "genre": return cold ? `${gvi(r.title)} đang được xem nhiều` : `${gvi(r.title)} hợp gu ${name}`;
    case "trending": return cold ? "Đang được chấm nhiều trong thể loại bạn chọn" : "Đang được chấm nhiều";
    case "new": return "Mới thêm vào kho";
    default: return r.title.replace(/^(Vì bạn đã xem )(.*)$/, (_, a, t) => a + displayTitle(t)); // đã cụ thể
  }
}

function Billboard({ data, onWatchlist }: { data: HomeRecs; onWatchlist: (id: number) => void }) {
  const hero = data.hero!;
  const m = hero.movie;
  const img = m.backdrop_url ?? m.poster_url;
  const src = { row: "hero", position: 0, request_id: data.request_id, model_version: data.model_version };
  const r = hero.reason;
  const meta = [m.year, ...m.genres.slice(0, 3).map(gvi), m.runtime && `${m.runtime} phút`].filter(Boolean);
  return (
    <section className={`bb ${img ? "" : "noimg"}`} style={{ "--h": hue(m.title) } as React.CSSProperties}>
      {img && <Image className="bb-img" src={img} alt="" fill priority sizes="100vw" />}
      <div className="bb-body">
        <h1 className="bb-title">{displayTitle(m.title)}</h1>
        <div className="bb-meta">
          {meta.map((x, i) => <span key={i}>{x}</span>)}
          {m.rating_count > 0 && <span className="score">★ {m.rating_avg.toFixed(1)} · {m.rating_count.toLocaleString("vi-VN")} lượt chấm</span>}
        </div>
        {m.overview && <p className="bb-desc">{m.overview}</p>}
        <div className="bb-actions">
          <Link className="pill white" href={`/movies/${m.id}`} onClick={() => rememberSource(m.id, src)}>
            <span aria-hidden>▶</span> Xem trailer
          </Link>
          <button className="pill grey" onClick={() => onWatchlist(m.id)}><span aria-hidden>＋</span> Xem sau</button>
        </div>
      </div>
      {r ? (
        <div className="bb-why">
          Vì bạn {r.rating ? <>chấm <b>{displayTitle(r.title)}</b> {r.rating}★</> : <>đã xem <b>{displayTitle(r.title)}</b></>}
          {r.shared_genres?.length ? <> · cùng {r.shared_genres.slice(0, 2).map(gvi).join(", ")}</> : null}
        </div>
      ) : data.cold ? <div className="bb-why">Đang được chấm nhiều trong thể loại bạn chọn</div> : null}
    </section>
  );
}

function Home() {
  const { user } = useAuth();
  const { data, loading, error, reload, setData } = useApi<HomeRecs>("/recommendations?surface=home");
  const toast = useToast();

  async function hide(id: number) {
    // ẩn ngay trên giao diện, rồi tải lại để nhận danh sách mới từ server
    setData((d) => d && { ...d, rows: d.rows.map((r) => ({ ...r, items: r.items.filter((i) => i.movie.id !== id) })) });
    await api(`/me/not-interested/${id}`, { method: "PUT" });
    toast("Đã ẩn phim này. Gợi ý của bạn đã được cập nhật.");
    reload();
  }

  async function watchlist(id: number) {
    await api(`/me/watchlist/${id}`, { method: "PUT" });
    toast("Đã thêm vào Danh sách của tôi");
  }

  if (error) return <main className="home"><div className="empty">Không tải được gợi ý: {error.message}</div></main>;
  if (loading && !data) return <main className="home"><div className="skeleton" style={{ height: 520, borderRadius: 20 }} /></main>;
  if (!data || !user) return null;

  const name = user.display_name.split(/\s+/).pop() ?? user.display_name;
  const rows = [...data.rows].sort((a, b) => ORDER[a.kind] - ORDER[b.kind]);
  const reasonFor = (it: RecItem) => (it.reason ? <>Vì bạn đã xem {displayTitle(it.reason.title)}</> : null);
  const left = data.threshold - data.n_interactions;

  return (
    <main className="home">
      {data.hero && <Billboard data={data} onWatchlist={watchlist} />}

      {data.cold && left > 0 && (
        <p className="nudge">
          Chấm thêm {left} phim bạn đã xem để trang này gợi ý riêng cho bạn. <Link href="/onboarding">Chấm ngay</Link>
        </p>
      )}

      {rows.map((r) => (
        <Row key={r.key} rowKey={r.key} title={titleOf(r, name, data.cold)} items={r.items}
          ranked={r.kind === "trending"} requestId={data.request_id} modelVersion={data.model_version}
          moreHref={r.kind === "because" ? undefined : rowMore(r)} onHide={hide} onWatchlist={watchlist}
          reasonOf={r.kind === "for_you" ? reasonFor : undefined} />
      ))}

      {user.is_admin && <p className="admin-note">Admin · danh sách sinh bởi mô hình {data.model_version} · request {data.request_id.slice(0, 8)}</p>}
    </main>
  );
}

export default function HomePage() {
  return <Guard><Home /></Guard>;
}
