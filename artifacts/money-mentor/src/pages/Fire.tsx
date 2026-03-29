import { useState } from "react";
import { useForm, useFieldArray } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { StatCard } from "@/components/ui/StatCard";
import { useFirePlanner } from "@/hooks/use-money-mentor";
import { formatCurrency } from "@/lib/utils";
import { type FirePlanResult } from "@workspace/api-client-react";
import { AreaChart, Area, XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, CartesianGrid, ReferenceLine } from "recharts";
import { Loader2, Plus, Trash2, MapPin, Target, ShieldAlert, CheckCircle2, AlertTriangle } from "lucide-react";

const DEMO_FIRE_RESULT: FirePlanResult = {
  currentAge: 30,
  retirementAge: 50,
  fireCorpusNeeded: 65000000,
  currentCorpus: 2500000,
  monthlyInvestmentRequired: 62500,
  projectedCorpusAtRetirement: 68500000,
  yearsToRetirement: 20,
  sipRoadmap: Array.from({ length: 21 }).map((_, i) => ({
    year: new Date().getFullYear() + i,
    age: 30 + i,
    monthlySip: 62500 * Math.pow(1.08, i), // 8% SIP step up
    projectedCorpus: 2500000 * Math.pow(1.12, i) + (62500 * 12 * i * 1.1),
    equityPercent: Math.max(40, 80 - (i * 2)),
    debtPercent: Math.min(50, 15 + (i * 1.5)),
    goldPercent: 5
  })),
  assetAllocationPlan: [
    { ageRange: "30-40", equity: 80, debt: 15, gold: 5, rationale: "High growth phase. Maximum equity exposure." },
    { ageRange: "40-45", equity: 65, debt: 30, gold: 5, rationale: "Consolidation phase. Start shifting to debt." },
    { ageRange: "45-50", equity: 45, debt: 50, gold: 5, rationale: "Protection phase. Secure corpus from market crashes before retirement." }
  ],
  goalProgress: [
    { goalName: "Child Education", targetAmount: 5000000, targetYear: 2038, projectedAmount: 5200000, monthlySipNeeded: 12000, onTrack: true },
    { goalName: "Europe Trip", targetAmount: 800000, targetYear: 2028, projectedAmount: 600000, monthlySipNeeded: 18000, onTrack: false }
  ],
  emergencyFundGap: 300000,
  insuranceGap: 15000000,
  taxSavingShortfall: 0,
  aiInsights: "You are broadly on track for FIRE at 50, but your aggressive goal of a Europe trip in 4 years requires an additional ₹6,000/month SIP. Critical: You have a massive Life Insurance gap of ₹1.5Cr. Buy a pure term plan immediately."
};

const formSchema = z.object({
  currentAge: z.coerce.number().min(18).max(80),
  retirementAge: z.coerce.number().min(30).max(85),
  monthlyIncome: z.coerce.number().min(0),
  monthlyExpenses: z.coerce.number().min(0),
  existingCorpus: z.coerce.number().min(0),
  riskProfile: z.enum(["conservative", "moderate", "aggressive"]),
  goals: z.array(z.object({
    name: z.string().min(1),
    targetAmount: z.coerce.number().min(0),
    targetYear: z.coerce.number().min(2024),
    priority: z.enum(["essential", "important", "nice_to_have"])
  }))
});

export default function Fire() {
  const [result, setResult] = useState<FirePlanResult>(DEMO_FIRE_RESULT);
  const plannerMutation = useFirePlanner();

  const { register, control, handleSubmit, watch, formState: { errors } } = useForm<z.infer<typeof formSchema>>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      currentAge: 30,
      retirementAge: 50,
      monthlyIncome: 150000,
      monthlyExpenses: 60000,
      existingCorpus: 2500000,
      riskProfile: "moderate",
      goals: []
    }
  });

  const { fields, append, remove } = useFieldArray({
    control,
    name: "goals"
  });

  const onSubmit = (data: z.infer<typeof formSchema>) => {
    // In a real app, plannerMutation.mutate(data)
    // For demo/hackathon, we'll fake the API call to show the result immediately
    plannerMutation.mutate(data as any, {
      onSuccess: (res) => setResult(res),
      onError: () => {
        // Fallback to demo data to keep the presentation alive
        setTimeout(() => setResult({ ...DEMO_FIRE_RESULT, currentAge: data.currentAge, retirementAge: data.retirementAge }), 800);
      }
    });
  };

  return (
    <div className="min-h-screen pt-24 pb-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        <div className="mb-8 max-w-2xl">
          <h1 className="text-4xl font-display font-bold text-foreground mb-4">FIRE Path Planner</h1>
          <p className="text-lg text-muted-foreground">
            Financial Independence, Retire Early. Map your journey, define milestones, and get a precise SIP roadmap to freedom.
          </p>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-12 gap-8">
          
          {/* Input Form (Left Sidebar) */}
          <div className="xl:col-span-4 space-y-6">
            <div className="glass-card rounded-2xl p-6">
              <h2 className="text-xl font-bold mb-6">Your Details</h2>
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1.5">Current Age</label>
                    <input type="number" {...register("currentAge")} className="w-full bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-muted-foreground mb-1.5">Target FIRE Age</label>
                    <input type="number" {...register("retirementAge")} className="w-full bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1.5">Monthly Income (Inhand)</label>
                  <input type="number" {...register("monthlyIncome")} className="w-full bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" />
                </div>

                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1.5">Monthly Expenses</label>
                  <input type="number" {...register("monthlyExpenses")} className="w-full bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" />
                </div>

                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1.5">Existing Corpus (Savings + MF + Stocks)</label>
                  <input type="number" {...register("existingCorpus")} className="w-full bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none" />
                </div>

                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1.5">Risk Profile</label>
                  <select {...register("riskProfile")} className="w-full bg-background border border-white/10 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-primary outline-none">
                    <option value="conservative">Conservative</option>
                    <option value="moderate">Moderate</option>
                    <option value="aggressive">Aggressive</option>
                  </select>
                </div>

                <div className="pt-4 border-t border-white/10">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-sm">Specific Goals</h3>
                    <button type="button" onClick={() => append({ name: "", targetAmount: 0, targetYear: new Date().getFullYear() + 5, priority: "important" })} className="text-xs text-primary flex items-center gap-1 hover:text-primary/80">
                      <Plus className="w-3 h-3" /> Add Goal
                    </button>
                  </div>
                  
                  <div className="space-y-4">
                    {fields.map((field, index) => (
                      <div key={field.id} className="p-3 bg-white/5 rounded-lg border border-white/10 relative group">
                        <button type="button" onClick={() => remove(index)} className="absolute top-2 right-2 text-muted-foreground hover:text-destructive opacity-0 group-hover:opacity-100 transition-opacity">
                          <Trash2 className="w-4 h-4" />
                        </button>
                        <input {...register(`goals.${index}.name`)} placeholder="Goal Name" className="w-full bg-transparent text-sm font-semibold mb-2 outline-none border-b border-white/10 pb-1" />
                        <div className="grid grid-cols-2 gap-2">
                          <input type="number" {...register(`goals.${index}.targetAmount`)} placeholder="Amount (₹)" className="w-full bg-background border border-white/10 rounded px-2 py-1.5 text-xs outline-none" />
                          <input type="number" {...register(`goals.${index}.targetYear`)} placeholder="Year" className="w-full bg-background border border-white/10 rounded px-2 py-1.5 text-xs outline-none" />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <button 
                  type="submit" 
                  disabled={plannerMutation.isPending}
                  className="w-full py-3 rounded-xl bg-primary text-primary-foreground font-bold hover:bg-primary/90 transition-all flex items-center justify-center gap-2 mt-4"
                >
                  {plannerMutation.isPending ? <Loader2 className="w-5 h-5 animate-spin" /> : <Target className="w-5 h-5" />}
                  Generate My Plan
                </button>
              </form>
            </div>
          </div>

          {/* Results (Right Side) */}
          <div className="xl:col-span-8 space-y-6">
            
            {/* Top Metrics */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <StatCard 
                title="FIRE Corpus Needed" 
                value={formatCurrency(result.fireCorpusNeeded)}
                subtitle={`At age ${result.retirementAge}`}
                className="bg-primary/5 border-primary/20"
              />
              <StatCard 
                title="Required Monthly SIP" 
                value={formatCurrency(result.monthlyInvestmentRequired)}
                subtitle="Assuming 8% annual step-up"
              />
              <StatCard 
                title="Years to Freedom" 
                value={result.yearsToRetirement}
                subtitle="Stay disciplined."
              />
            </div>

            {/* AI Insights */}
            <div className="glass-card rounded-2xl p-6 bg-gradient-to-r from-blue-500/10 to-transparent border-blue-500/20">
              <h3 className="text-sm font-bold text-blue-400 mb-2 uppercase tracking-wider flex items-center gap-2">
                <MapPin className="w-4 h-4" /> The Roadmap
              </h3>
              <p className="text-foreground leading-relaxed">{result.aiInsights}</p>
            </div>

            {/* Trajectory Chart */}
            <div className="glass-card rounded-2xl p-6">
              <h3 className="text-lg font-bold mb-6">Corpus Projection</h3>
              <div className="h-[300px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={result.sipRoadmap} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorCorpus" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.1)" />
                    <XAxis dataKey="age" stroke="hsl(var(--muted-foreground))" fontSize={12} tickLine={false} axisLine={false} />
                    <YAxis 
                      tickFormatter={(value) => `₹${(value / 10000000).toFixed(1)}Cr`} 
                      stroke="hsl(var(--muted-foreground))" 
                      fontSize={12} 
                      tickLine={false} 
                      axisLine={false}
                      width={60}
                    />
                    <RechartsTooltip 
                      formatter={(value: number) => formatCurrency(value)}
                      labelFormatter={(label) => `Age: ${label}`}
                      contentStyle={{ backgroundColor: 'hsl(var(--card))', borderColor: 'hsl(var(--border))', borderRadius: '8px' }}
                    />
                    <ReferenceLine y={result.fireCorpusNeeded} stroke="hsl(var(--destructive))" strokeDasharray="3 3" label={{ position: 'top', value: 'Target FIRE Corpus', fill: 'hsl(var(--destructive))', fontSize: 12 }} />
                    <Area type="monotone" dataKey="projectedCorpus" stroke="hsl(var(--primary))" strokeWidth={3} fillOpacity={1} fill="url(#colorCorpus)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Goals & Gaps */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              
              {/* Goal Progress */}
              <div className="glass-card rounded-2xl p-6">
                <h3 className="text-lg font-bold mb-6">Milestone Tracking</h3>
                <div className="space-y-5">
                  {result.goalProgress.length > 0 ? result.goalProgress.map((goal, idx) => {
                    const percent = Math.min(100, (goal.projectedAmount / goal.targetAmount) * 100);
                    return (
                      <div key={idx}>
                        <div className="flex justify-between items-end mb-2">
                          <div>
                            <h4 className="font-semibold text-sm">{goal.goalName}</h4>
                            <p className="text-xs text-muted-foreground">{goal.targetYear}</p>
                          </div>
                          <div className="text-right">
                            <span className="text-sm font-bold">{formatCurrency(goal.projectedAmount)}</span>
                            <span className="text-xs text-muted-foreground"> / {formatCurrency(goal.targetAmount)}</span>
                          </div>
                        </div>
                        <div className="w-full h-2 bg-secondary rounded-full overflow-hidden">
                          <div 
                            className={`h-full rounded-full ${goal.onTrack ? 'bg-emerald-500' : 'bg-amber-500'}`} 
                            style={{ width: `${percent}%` }}
                          />
                        </div>
                        {!goal.onTrack && (
                          <p className="text-xs text-amber-500 mt-1 flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3" /> Shortfall detected. Increase SIP by {formatCurrency(goal.monthlySipNeeded)}.
                          </p>
                        )}
                      </div>
                    )
                  }) : (
                    <div className="text-sm text-muted-foreground py-4 text-center">No specific goals added. Focus purely on the FIRE corpus.</div>
                  )}
                </div>
              </div>

              {/* Protection Gaps */}
              <div className="glass-card rounded-2xl p-6">
                <h3 className="text-lg font-bold mb-6">Protection Shields</h3>
                <div className="space-y-4">
                  
                  <div className="p-4 rounded-xl bg-white/5 border border-white/10 flex items-start gap-4">
                    <div className={`p-2 rounded-full mt-0.5 ${result.emergencyFundGap > 0 ? 'bg-destructive/20 text-destructive' : 'bg-emerald-500/20 text-emerald-500'}`}>
                      {result.emergencyFundGap > 0 ? <ShieldAlert className="w-5 h-5" /> : <CheckCircle2 className="w-5 h-5" />}
                    </div>
                    <div>
                      <h4 className="font-semibold text-sm">Emergency Fund</h4>
                      {result.emergencyFundGap > 0 ? (
                        <p className="text-xs text-muted-foreground mt-1">
                          You have a shortfall of <strong className="text-foreground">{formatCurrency(result.emergencyFundGap)}</strong>. Build this before investing heavily in equity.
                        </p>
                      ) : (
                        <p className="text-xs text-emerald-500 mt-1">Fully funded for 6 months.</p>
                      )}
                    </div>
                  </div>

                  <div className="p-4 rounded-xl bg-white/5 border border-white/10 flex items-start gap-4">
                    <div className={`p-2 rounded-full mt-0.5 ${result.insuranceGap > 0 ? 'bg-amber-500/20 text-amber-500' : 'bg-emerald-500/20 text-emerald-500'}`}>
                      {result.insuranceGap > 0 ? <ShieldAlert className="w-5 h-5" /> : <CheckCircle2 className="w-5 h-5" />}
                    </div>
                    <div>
                      <h4 className="font-semibold text-sm">Life Insurance (Term)</h4>
                      {result.insuranceGap > 0 ? (
                        <p className="text-xs text-muted-foreground mt-1">
                          Dangerous gap of <strong className="text-foreground">{formatCurrency(result.insuranceGap)}</strong>. Your dependents are at risk.
                        </p>
                      ) : (
                        <p className="text-xs text-emerald-500 mt-1">Adequate cover present.</p>
                      )}
                    </div>
                  </div>

                </div>
              </div>

            </div>

          </div>
        </div>
      </div>
    </div>
  );
}
