import { Link, useLocation } from "wouter";
import { cn } from "@/lib/utils";
import { LineChart, Calculator, MapPin, Sparkles, GitBranch } from "lucide-react";

export function Navbar() {
  const [location] = useLocation();

  const navItems = [
    { href: "/portfolio", label: "Portfolio X-Ray", icon: LineChart },
    { href: "/tax", label: "Tax Wizard", icon: Calculator },
    { href: "/fire", label: "FIRE Planner", icon: MapPin },
    { href: "/agents", label: "Agent Monitor", icon: GitBranch },
  ];

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 glass-panel">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20">
          <div className="flex-shrink-0 flex items-center gap-2">
            <Link href="/" className="flex items-center gap-2 group">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary to-accent flex items-center justify-center shadow-lg shadow-primary/20 group-hover:shadow-primary/40 transition-all">
                <Sparkles className="w-5 h-5 text-primary-foreground" />
              </div>
              <span className="font-display font-bold text-xl tracking-tight text-foreground">
                Money<span className="text-gradient">Mentor</span>
              </span>
            </Link>
          </div>
          
          <div className="hidden md:block">
            <div className="ml-10 flex items-baseline space-x-1">
              {navItems.map((item) => {
                const isActive = location === item.href;
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "px-4 py-2.5 rounded-lg text-sm font-semibold transition-all duration-200 flex items-center gap-2",
                      isActive 
                        ? "bg-white/10 text-white shadow-sm" 
                        : "text-muted-foreground hover:bg-white/5 hover:text-white"
                    )}
                  >
                    <Icon className={cn("w-4 h-4", isActive ? "text-primary" : "text-muted-foreground")} />
                    {item.label}
                  </Link>
                );
              })}
            </div>
          </div>

        </div>
      </div>
    </nav>
  );
}
