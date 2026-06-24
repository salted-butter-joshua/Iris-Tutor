"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { clsx } from "clsx";
import {
  BarChart3,
  BookOpen,
  BookMarked,
  Compass,
  Library,
  LogOut,
  MessageCircle,
  RefreshCw,
  Settings,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/lib/auth";

const NAV = [
  { href: "/practice", label: "练习", icon: BookOpen, matchPrefix: "/practice" },
  { href: "/discover", label: "发现", icon: Compass, matchPrefix: "/discover" },
  { href: "/vocabulary", label: "词汇", icon: BookMarked, matchPrefix: "/vocabulary" },
  { href: "/library", label: "题库", icon: Library, matchPrefix: "/library" },
  { href: "/review", label: "复习", icon: RefreshCw, matchPrefix: "/review" },
  { href: "/chat", label: "对话", icon: MessageCircle, matchPrefix: "/chat" },
  { href: "/stats", label: "统计", icon: BarChart3, matchPrefix: "/stats" },
  { href: "/settings", label: "设置", icon: Settings, matchPrefix: "/settings" },
];

function navActive(pathname: string, href: string, matchPrefix?: string) {
  if (matchPrefix) return pathname === href || pathname.startsWith(`${matchPrefix}/`);
  return pathname === href;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen bg-stone-50">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-stone-200 bg-white lg:block">
        <div className="flex h-full flex-col p-6">
          <Link href="/practice" className="flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-iris-600 text-white">
              <Sparkles className="h-5 w-5" />
            </div>
            <span className="text-lg font-semibold">Iris</span>
          </Link>
          <nav className="mt-10 flex flex-1 flex-col gap-1">
            {NAV.map(({ href, label, icon: Icon, matchPrefix }) => {
              const active = navActive(pathname, href, matchPrefix);
              return (
                <Link
                  key={href}
                  href={href}
                  className={clsx(
                    "flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition-colors",
                    active
                      ? "bg-iris-600 text-white"
                      : "text-stone-600 hover:bg-stone-100",
                  )}
                >
                  <Icon className="h-5 w-5" />
                  {label}
                </Link>
              );
            })}
          </nav>
          <div className="border-t border-stone-100 pt-4">
            <p className="truncate text-sm font-medium">{user?.handle}</p>
            <button
              onClick={logout}
              className="mt-2 flex items-center gap-2 text-sm text-stone-500 hover:text-stone-800"
            >
              <LogOut className="h-4 w-4" />
              退出
            </button>
          </div>
        </div>
      </aside>

      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-stone-200 bg-white/90 px-4 py-3 backdrop-blur lg:hidden">
        <Link href="/practice" className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-iris-600" />
          <span className="font-semibold">Iris</span>
        </Link>
        <span className="text-sm text-stone-500">{user?.handle}</span>
      </header>

      <main className="lg:pl-64">
        <div className="mx-auto max-w-2xl px-4 py-6 pb-24 lg:py-10">{children}</div>
      </main>

      <nav className="fixed bottom-0 left-0 right-0 z-20 flex border-t border-stone-200 bg-white lg:hidden">
        {NAV.map(({ href, label, icon: Icon, matchPrefix }) => {
          const active = navActive(pathname, href, matchPrefix);
          return (
            <Link
              key={href}
              href={href}
              className={clsx(
                "flex flex-1 flex-col items-center gap-1 py-3 text-xs",
                active ? "text-iris-600" : "text-stone-500",
              )}
            >
              <Icon className="h-5 w-5" />
              {label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
