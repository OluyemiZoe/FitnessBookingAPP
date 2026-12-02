import { useState } from "react";
import { Link, NavLink } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";
import { ROLES, ROLE_LABELS } from "../../utils/constants";
import { cx } from "../../utils/format";
import Avatar from "../ui/Avatar";
import Button from "../ui/Button";
import Icon from "../ui/Icon";

function linksFor(user) {
  const links = [];

  if (user) links.push({ to: "/dashboard", label: "Dashboard" });

  links.push({ to: "/classes", label: "Classes" });

  if (user) links.push({ to: "/fitness", label: "My fitness" });

  if (user?.role !== ROLES.ADMIN) links.push({ to: "/plans", label: "Plans" });

  if (user?.role === ROLES.STUDENT) {
    links.push({ to: "/my-bookings", label: "My bookings" }, { to: "/my-plan", label: "My plan" });
  }

  if (user?.role === ROLES.INSTRUCTOR) {
    links.push({ to: "/teaching", label: "Teaching" });
  }

  if (user?.role === ROLES.ADMIN) {
    links.push(
      { to: "/admin/bookings", label: "Bookings" },
      { to: "/admin/classes", label: "Manage classes" },
      { to: "/admin/users", label: "Users" },
      { to: "/admin/plans", label: "Plans & payments" }
    );
  }

  return links;
}

function navLinkClass({ isActive }) {
  return cx(
    "rounded-full px-3.5 py-2 text-sm font-medium transition",
    isActive ? "bg-violet-100 text-violet-700" : "text-slate-600 hover:bg-violet-50"
  );
}

export default function Navbar() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);

  const links = linksFor(user);

  return (
    <header className="sticky top-0 z-30 border-b border-violet-100 bg-white/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <Link to={user ? "/dashboard" : "/classes"} className="group flex items-center gap-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-linear-to-br from-violet-600 to-fuchsia-500 text-white shadow-md shadow-violet-300/60 transition group-hover:-rotate-6 group-hover:shadow-lg">
            <Icon name="dumbbell" />
          </span>
          <span className="text-lg font-bold text-violet-700">Fitness Booking</span>
        </Link>

        <nav className="hidden items-center gap-1 xl:flex">
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} className={navLinkClass}>
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-3 xl:flex">
          {user ? (
            <>
              <Link to="/profile" className="flex items-center gap-2 rounded-full pr-2 transition hover:bg-violet-50">
                <Avatar user={user} size="sm" />
                <span className="text-left text-sm leading-tight">
                  <span className="block font-medium text-slate-800">{user.name}</span>
                  <span className="block text-xs text-slate-500">{ROLE_LABELS[user.role]}</span>
                </span>
              </Link>
              <Button variant="secondary" size="sm" onClick={logout}>
                Log out
              </Button>
            </>
          ) : (
            <>
              <Link to="/login" className="rounded-full px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-violet-50 hover:text-violet-700">
                Log in
              </Link>
              <Link
                to="/register"
                className="rounded-full bg-linear-to-r from-violet-600 to-fuchsia-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
              >
                Sign up
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="rounded-md p-2 text-slate-600 hover:bg-violet-50 xl:hidden"
          onClick={() => setOpen((value) => !value)}
          aria-label="Toggle menu"
          aria-expanded={open}
        >
          {open ? "✕" : "☰"}
        </button>
      </div>

      {open && (
        <div className="space-y-1 border-t border-violet-100 px-4 py-3 xl:hidden" onClick={() => setOpen(false)}>
          {links.map((link) => (
            <NavLink key={link.to} to={link.to} className={navLinkClass}>
              {link.label}
            </NavLink>
          ))}

          {user ? (
            <>
              <NavLink to="/profile" className={navLinkClass}>
                Profile ({user.name})
              </NavLink>
              <button
                type="button"
                onClick={logout}
                className="block w-full rounded-full px-3.5 py-2 text-left text-sm font-medium text-red-600 hover:bg-red-50"
              >
                Log out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login" className={navLinkClass}>
                Log in
              </NavLink>
              <NavLink to="/register" className={navLinkClass}>
                Sign up
              </NavLink>
            </>
          )}
        </div>
      )}
    </header>
  );
}
