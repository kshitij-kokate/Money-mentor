import { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: ReactNode;
  trend?: {
    value: number;
    label: string;
    isPositive?: boolean;
  };
  className?: string;
}

export function StatCard({ title, value, subtitle, icon, trend, className }: StatCardProps) {
  return (
    <div className={cn("glass-card rounded-2xl p-6 relative overflow-hidden group min-h-[168px]", className)}>
      {/* Subtle background glow */}
      <div className="absolute -top-10 -right-10 w-32 h-32 bg-primary/10 rounded-full blur-3xl group-hover:bg-primary/20 transition-all duration-500" />
      
      <div className="flex justify-between items-start relative z-10">
        <div className="space-y-2 min-w-0">
          <p className="text-sm font-medium text-muted-foreground">{title}</p>
          <h3 className="text-3xl font-display font-bold text-foreground leading-tight break-words">{value}</h3>
          {subtitle && (
            <p className="text-sm text-muted-foreground leading-relaxed break-words max-w-[22ch]">{subtitle}</p>
          )}
          
          {trend && (
            <div className="flex items-center gap-2 mt-2">
              <span className={cn(
                "inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold",
                trend.isPositive ? "bg-emerald-500/10 text-emerald-500" : "bg-destructive/10 text-destructive"
              )}>
                {trend.isPositive ? "+" : ""}{trend.value}%
              </span>
              <span className="text-xs text-muted-foreground">{trend.label}</span>
            </div>
          )}
        </div>
        {icon && (
          <div className="p-3 rounded-xl bg-white/5 border border-white/10 text-primary">
            {icon}
          </div>
        )}
      </div>
    </div>
  );
}
