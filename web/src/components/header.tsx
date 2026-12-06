"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "./providers";

export function initials(name: string) {
  return name.split(/\s+/).filter(Boolean).slice(-2).map((w) => w[0]?.toUpperCase()).join("") || "?";
}

export function Header() {
  const { user } = useAuth();
  const path = usePathname();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  // Header trong suốt ở đầu trang, chuyển nền đặc khi cuộn — nội dung luôn là thứ nổi bật nhất
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 8);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  useEffect(() => { if (open) input.current?.focus(); }, [open]);

  if (!user || path === "/onboarding" || path === "/login" || path === "/register") return null;

  const nav = [
    { href: "/", label: "Trang chủ" },
    { href: "/search", label: "Khám phá" },
    { href: "/profile", label: "Danh sách của tôi" },
    ...(user.is_admin ? [{ href: "/admin", label: "Quản trị" }, { href: "/lab", label: "Lab" }] : []),
  ];
  const on = (h: string) => (h === "/" ? path === "/" : path.startsWith(h));

  return (
    <header className={`app ${scrolled ? "solid" : ""}`}>
      <Link href="/" className="logo">Cine<span>Rec</span></Link>
      <nav className="main">
        {nav.map((n) => (
          <Link key={n.href} href={n.href} className={on(n.href) ? "on" : ""}>{n.label}</Link>
        ))}
      </nav>
      <form
        className={`hsearch ${open || q ? "open" : ""}`}
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          if (q.trim()) router.push(`/search?q=${encodeURIComponent(q.trim())}`);
        }}
      >
        <button type="button" className="hs-icon" aria-label="Tìm phim" onClick={() => setOpen(true)}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden>
            <circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" strokeLinecap="round" />
          </svg>
        </button>
        <input ref={input} value={q} onChange={(e) => setQ(e.target.value)} onBlur={() => !q && setOpen(false)}
          placeholder="Tên phim, đạo diễn…" aria-label="Tìm phim" />
      </form>
      <Link href="/profile" className="avatar" title="Hồ sơ">{initials(user.display_name)}</Link>
    </header>
  );
}
