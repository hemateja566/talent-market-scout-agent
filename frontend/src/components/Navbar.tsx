import { Link, Outlet, useLocation } from "react-router-dom"

export default function Navbar() {
  const location = useLocation()
  const nav = [
    { to: "/", label: "Dashboard" },
    { to: "/search", label: "New Search" },
  ]
  return (
    <>
      <nav className="sticky top-0 z-50 bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded bg-joveo-600 flex items-center justify-center text-white font-bold text-xs">
                J
              </div>
              <span className="font-bold text-joveo-900 tracking-tight">Talent Market Scout</span>
            </div>
            <div className="flex items-center gap-1">
              {nav.map((item) => {
                const active = location.pathname === item.to || (item.to !== "/" && location.pathname.startsWith(item.to))
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={`px-3 py-2 rounded-md text-sm font-medium transition ${
                      active
                        ? "bg-joveo-100 text-joveo-700"
                        : "text-gray-600 hover:bg-gray-100"
                    }`}
                  >
                    {item.label}
                  </Link>
                )
              })}
            </div>
          </div>
        </div>
      </nav>
      <Outlet />
    </>
  )
}
