"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { displayTitle, gvi } from "@/lib/genres";
import { rememberSource, track, type ClickSource } from "@/lib/events";
import type { Movie, RecItem } from "@/lib/types";
import { Backdrop, Poster } from "./poster";

export function MovieCard({ movie, reason, rank, source, onHide }: {
  movie: Movie;
  reason?: React.ReactNode;
  rank?: number;
  source?: ClickSource;
  onHide?: (id: number) => void;
}) {
  return (
    <Link href={`/movies/${movie.id}`} className="mcard" onClick={() => source && rememberSource(movie.id, source)}>
      {rank && <div className="rank" aria-hidden>{rank}</div>}
      <Poster movie={movie} />
      {onHide && (
        <button className="x" title="Không quan tâm" aria-label={`Không quan tâm ${movie.title}`}
          onClick={(e) => { e.preventDefault(); e.stopPropagation(); onHide(movie.id); }}>✕</button>
      )}
      <div className="meta">
        {movie.is_new ? <span className="tag" style={{ color: "var(--info)" }}>Mới</span>
          : movie.rating_count > 0 ? <span style={{ color: "var(--accent)" }}>★ {movie.rating_avg.toFixed(1)}</span> : null}
        <span>{movie.year ?? ""}</span>
      </div>
      {/* poster thay thế đã in sẵn tên phim */}
      {movie.poster_url && <div className="ttl">{displayTitle(movie.title)}</div>}
      {reason && <div className="reason">{reason}</div>}
    </Link>
  );
}

/**
 * Thẻ ngang 16:9 trong một hàng. Rê chuột (có độ trễ) thì thẻ phóng to và hiện nút + thông tin,
 * để người dùng xem trước phim mà không rời trang (docs/phan_tich_ui_netflix.md mục 2.6).
 */
function TitleCard({ movie, reason, rank, edge, source, onHide, onWatchlist }: {
  movie: Movie;
  reason?: React.ReactNode;
  rank?: number;
  edge?: "first" | "last";
  source: ClickSource;
  onHide?: (id: number) => void;
  onWatchlist?: (id: number) => void;
}) {
  const href = `/movies/${movie.id}`;
  const go = () => rememberSource(movie.id, source);
  const stop = (fn: () => void) => (e: React.MouseEvent) => { e.preventDefault(); e.stopPropagation(); fn(); };
  return (
    <div className={`tc ${edge ?? ""}`}>
      <div className="tc-in">
        <Link href={href} className="tc-art" onClick={go} aria-label={movie.title}>
          <Backdrop movie={movie} />
          {rank && <span className="tc-rank">#{rank}</span>}
          {movie.is_new && <span className="tc-new">Mới thêm</span>}
        </Link>
        <div className="tc-info">
          <div className="tc-btns">
            <Link href={href} className="cb play" onClick={go} title="Xem trailer" aria-label={`Xem trailer ${movie.title}`}>▶</Link>
            {onWatchlist && <button className="cb" title="Thêm vào xem sau" aria-label={`Xem sau ${movie.title}`}
              onClick={stop(() => onWatchlist(movie.id))}>＋</button>}
            {onHide && <button className="cb" title="Không quan tâm" aria-label={`Không quan tâm ${movie.title}`}
              onClick={stop(() => onHide(movie.id))}>✕</button>}
            <Link href={href} className="cb more" onClick={go} title="Chi tiết" aria-label={`Chi tiết ${movie.title}`}>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" aria-hidden><path d="m6 9 6 6 6-6" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </Link>
          </div>
          <div className="tc-name">{displayTitle(movie.title)}</div>
          <div className="tc-meta">
            {movie.rating_count > 0 && <span className="score">★ {movie.rating_avg.toFixed(1)}</span>}
            {movie.year && <span>{movie.year}</span>}
            {movie.runtime && <span>{movie.runtime} phút</span>}
          </div>
          <div className="tc-genres">{movie.genres.slice(0, 3).map(gvi).join(" • ")}</div>
          {reason && <div className="tc-why">{reason}</div>}
        </div>
      </div>
    </div>
  );
}

/**
 * Một hàng phim: tiêu đề ngắn (không phụ đề), thẻ ngang, lật trang bằng mũi tên ở mép, thẻ cuối lộ một phần.
 * Ghi sự kiện impression một lần khi hàng hiện trên màn hình.
 */
export function Row({ rowKey, title, items, ranked, requestId, modelVersion, moreHref, onHide, onWatchlist, reasonOf }: {
  rowKey: string;
  title: string;
  subtitle?: string; // giữ để tương thích, không hiển thị
  items: RecItem[];
  ranked?: boolean;
  requestId?: string;
  modelVersion?: string;
  moreHref?: string;
  onHide?: (id: number) => void;
  onWatchlist?: (id: number) => void;
  reasonOf?: (it: RecItem) => React.ReactNode;
}) {
  const ref = useRef<HTMLElement>(null);
  const vp = useRef<HTMLDivElement>(null);
  const sent = useRef<string | null>(null);
  const [page, setPage] = useState(0);
  const [per, setPer] = useState(5);

  useEffect(() => {
    const read = () => {
      const v = vp.current && parseInt(getComputedStyle(vp.current).getPropertyValue("--per"), 10);
      if (v) setPer(v);
    };
    read();
    window.addEventListener("resize", read);
    return () => window.removeEventListener("resize", read);
  }, []);

  useEffect(() => {
    const el = ref.current;
    if (!el || !items.length || sent.current === requestId) return;
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting && sent.current !== requestId) {
        sent.current = requestId ?? "x";
        track("impression", {
          request_id: requestId, model_version: modelVersion,
          payload: { row: rowKey, movie_ids: items.map((i) => i.movie.id), positions: items.map((_, i) => i) },
        });
        io.disconnect();
      }
    }, { threshold: 0.4 });
    io.observe(el);
    return () => io.disconnect();
  }, [items, requestId, modelVersion, rowKey]);

  const pages = Math.max(1, Math.ceil(items.length / per));
  const p = Math.min(page, pages - 1);

  return (
    <section className="lrow" ref={ref}>
      <h2 className="lrow-title">
        {moreHref ? <Link href={moreHref}>{title}<span className="explore">Xem tất cả ›</span></Link> : title}
      </h2>
      {items.length ? (
        <div className="lrow-vp" ref={vp}>
          {p > 0 && <button className="pager-btn prev" aria-label="Trang trước" onClick={() => setPage(p - 1)}>‹</button>}
          <div className="lrow-track" style={{ "--page": p } as React.CSSProperties}>
            {items.map((it, i) => {
              const k = i - p * per;
              return (
                <TitleCard key={it.movie.id} movie={it.movie} rank={ranked ? i + 1 : undefined}
                  edge={k === 0 ? "first" : k === per - 1 ? "last" : undefined}
                  reason={reasonOf?.(it)} onHide={onHide} onWatchlist={onWatchlist}
                  source={{ row: rowKey, position: i, request_id: requestId, model_version: modelVersion }} />
              );
            })}
          </div>
          {p < pages - 1 && <button className="pager-btn next" aria-label="Trang sau" onClick={() => setPage(p + 1)}>›</button>}
        </div>
      ) : <div className="dim">Không còn phim nào trong hàng này.</div>}
    </section>
  );
}

export const genreLine = (m: Movie, n = 2) => m.genres.slice(0, n).map(gvi).join(" · ");
