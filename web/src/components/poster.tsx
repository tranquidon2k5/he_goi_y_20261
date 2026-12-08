"use client";

import Image from "next/image";
import { useState } from "react";
import { displayTitle, gvi } from "@/lib/genres";
import type { Movie } from "@/lib/types";

export function hue(s: string) {
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}

/**
 * Poster TMDB nếu có, không thì thẻ chữ dựng từ tiêu đề (PRD mục 10: thiếu metadata TMDB).
 * Thẻ chữ dùng nền tối trung tính ánh rất nhẹ theo tên phim — không gradient bão hoà, không ký hiệu trang trí (U6).
 */
export function Poster({ movie, className = "", sizes = "170px", priority = false }:
  { movie: Movie; className?: string; sizes?: string; priority?: boolean }) {
  const [broken, setBroken] = useState(false);
  const h = hue(movie.title);
  const img = movie.poster_url && !broken;
  return (
    <div
      className={`poster ${img ? "has-img" : ""} ${className}`}
      style={{ "--pg": `hsl(${h} 12% 17%)` } as React.CSSProperties}
    >
      {img && (
        <Image className="pimg" src={movie.poster_url!} alt={movie.title} fill sizes={sizes} priority={priority}
          onError={() => setBroken(true)} />
      )}
      <div className="pt">{displayTitle(movie.title)}</div>
      <div className="py">{[movie.year, movie.genres[0] && gvi(movie.genres[0])].filter(Boolean).join(" · ")}</div>
    </div>
  );
}

/**
 * Ảnh ngang 16:9 cho thẻ trong hàng: backdrop TMDB in sẵn tên phim → backdrop trơn → poster → thẻ chữ.
 * Ảnh lỗi thì chuyển sang ảnh kế tiếp. Ảnh không in tên phim thì kèm nhãn tên nhỏ ở góc dưới để vẫn nhận ra phim.
 * Thẻ chữ (khi chưa có ảnh) chỉ dùng nền tối trung tính, ánh màu rất nhẹ theo tên phim để các thẻ cạnh nhau
 * không giống hệt nhau — không gradient bão hoà, không ký hiệu trang trí.
 */
export function Backdrop({ movie, sizes = "(max-width: 900px) 45vw, 20vw", priority = false }:
  { movie: Movie; sizes?: string; priority?: boolean }) {
  const [skip, setSkip] = useState(0);
  const srcs = [movie.title_backdrop_url, movie.backdrop_url, movie.poster_url].filter((s): s is string => !!s);
  const src = srcs[skip] ?? null;
  const titled = !!src && src === movie.title_backdrop_url;
  return (
    <div className={`bd ${src ? "img" : "txt"} ${titled ? "titled" : ""}`} style={{ "--h": hue(movie.title) } as React.CSSProperties}>
      {src ? <>
        <Image key={src} src={src} alt="" fill sizes={sizes} priority={priority} onError={() => setSkip((n) => n + 1)} />
        {!titled && <span className="bd-cap">{displayTitle(movie.title)}</span>}
      </>
        : <>
          <span className="bd-title">{displayTitle(movie.title)}</span>
          <span className="bd-year">{movie.year ?? ""}</span>
        </>}
    </div>
  );
}
