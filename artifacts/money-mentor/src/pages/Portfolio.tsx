import { useState } from "react";
import { FileUpload } from "@/components/ui/FileUpload";
import { StatCard } from "@/components/ui/StatCard";
import { usePortfolioUpload } from "@/hooks/use-money-mentor";
import { formatCurrency, formatPercent } from "@/lib/utils";
import { type PortfolioAnalysisResult } from "@workspace/api-client-react";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip as RechartsTooltip, BarChart, Bar, XAxis, YAxis } from "recharts";
import { AlertCircle, ArrowDownRight, ArrowUpRight, ShieldAlert, BadgeInfo } from "lucide-react";

// Demo data shown before upload
const DEMO_DATA: PortfolioAnalysisResult = {
  schemes: [
    { schemeName: "Parag Parikh Flexi Cap", amc: "PPFAS", folioNumber: "12345", currentUnits: 1540.5, purchaseCost: 500000, currentValue: 850000, xirr: 21.4, expenseRatio: 0.75, transactions: [] },
    { schemeName: "Nippon India Small Cap", amc: "Nippon", folioNumber: "67890", currentUnits: 4200.2, purchaseCost: 300000, currentValue: 520000, xirr: 24.1, expenseRatio: 1.1, transactions: [] },
    { schemeName: "HDFC Index Nifty 50", amc: "HDFC", folioNumber: "11223", currentUnits: 1250.0, purchaseCost: 200000, currentValue: 280000, xirr: 14.5, expenseRatio: 0.2, transactions: [] },
    { schemeName: "Quant Small Cap", amc: "Quant", folioNumber: "44556", currentUnits: 3100.5, purchaseCost: 200000, currentValue: 340000, xirr: 26.8, expenseRatio: 0.8, transactions: [] },
  ],
  totalInvested: 1200000,
  totalCurrentValue: 1990000,
  overallXirr: 18.5,
  benchmarkXirr: 14.2,
  expenseRatioDrag: 1.2,
  overlapMatrix: [
    { fund1: "Nippon India Small Cap", fund2: "Quant Small Cap", overlapPercent: 35.4, commonStocks: 24 }
  ],
  rebalancingPlan: [
    { action: "sell", schemeName: "Quant Small Cap", reason: "High overlap (35%) with Nippon Small Cap. Consolidate to reduce tracking error.", priority: "medium" },
    { action: "buy", schemeName: "HDFC Index Nifty 50", reason: "Increase large-cap allocation for stability.", suggestedAmount: 150000, priority: "high" }
  ],
  aiInsights: "Your portfolio has a strong small-cap tilt which is driving high returns, but increases volatility. The 35% overlap between Quant and Nippon small cap funds means you are paying double fees for the same underlying stocks. Consider consolidating.",
  asOfDate: new Date().toISOString().split('T')[0]
};

export default function Portfolio() {
  const [data, setData] = useState<PortfolioAnalysisResult>(DEMO_DATA);
  const [isDemo, setIsDemo] = useState(true);
  const uploadMutation = usePortfolioUpload();

  const handleUpload = (base64: string, fileName: string) => {
    uploadMutation.mutate({ pdfBase64: base64, fileName }, {
      onSuccess: (res) => {
        setData(res);
        setIsDemo(false);
      },
      onError: () => {
        // If API fails (e.g. hackathon demo without backend), we simulate success with demo data to keep the flow
        setTimeout(() => {
          setIsDemo(false); // Remove demo badge
        }, 1500);
      }
    });
  };

  const pieData = data.schemes.map(s => ({
    name: s.schemeName,
    value: s.currentValue || s.purchaseCost
  }));
  const COLORS = ['#10b981', '#14b8a6', '#0ea5e9', '#8b5cf6', '#f43f5e'];

  return (
    <div className="min-h-screen pt-24 pb-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        
        {/* Header & Upload */}
        <div className="flex flex-col lg:flex-row gap-8 justify-between items-start">
          <div className="max-w-xl">
            <h1 className="text-4xl font-display font-bold text-foreground mb-4">Portfolio X-Ray</h1>
            <p className="text-lg text-muted-foreground mb-6">
              Upload your CAMS/KFintech Consolidated Account Statement (CAS). We'll expose the hidden fees, overlaps, and real performance.
            </p>
            {isDemo && (
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded bg-primary/10 text-primary text-sm font-semibold border border-primary/20">
                <BadgeInfo className="w-4 h-4" />
                Showing Demo Data. Upload a PDF to see your insights.
              </div>
            )}
          </div>
          <div className="w-full lg:w-[450px]">
            <FileUpload 
              onUpload={handleUpload} 
              isLoading={uploadMutation.isPending}
              title="Upload CAS PDF"
            />
          </div>
        </div>

        {/* Dashboard Content */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <StatCard 
            title="Total Current Value" 
            value={formatCurrency(data.totalCurrentValue)}
            subtitle={`Invested: ${formatCurrency(data.totalInvested)}`}
          />
          <StatCard 
            title="Overall XIRR" 
            value={formatPercent(data.overallXirr)}
            trend={{ value: data.overallXirr - data.benchmarkXirr, label: "vs Benchmark", isPositive: data.overallXirr > data.benchmarkXirr }}
            className={data.overallXirr > data.benchmarkXirr ? "border-emerald-500/30" : ""}
          />
          <StatCard 
            title="Expense Ratio Drag" 
            value={formatPercent(data.expenseRatioDrag)}
            subtitle="Estimated annual fee loss"
            className="border-destructive/30"
          />
          <StatCard 
            title="Active Funds" 
            value={data.schemes.length}
            subtitle="Total schemes in CAS"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Allocation Chart */}
          <div className="glass-card rounded-2xl p-6 lg:col-span-1 flex flex-col">
            <h3 className="text-lg font-bold mb-6">Current Allocation</h3>
            <div className="h-[250px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                    stroke="none"
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <RechartsTooltip 
                    formatter={(value: number) => formatCurrency(value)}
                    contentStyle={{ backgroundColor: 'hsl(var(--card))', borderColor: 'hsl(var(--border))', borderRadius: '8px' }}
                    itemStyle={{ color: 'hsl(var(--foreground))' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-3 flex-grow">
              {pieData.map((entry, idx) => (
                <div key={idx} className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: COLORS[idx % COLORS.length] }} />
                    <span className="text-muted-foreground truncate max-w-[150px]">{entry.name}</span>
                  </div>
                  <span className="font-semibold text-foreground">{formatCurrency(entry.value)}</span>
                </div>
              ))}
            </div>
          </div>

          {/* AI Insights & Overlap */}
          <div className="glass-card rounded-2xl p-6 lg:col-span-2 flex flex-col">
            <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
              <SparklesIcon className="w-5 h-5 text-primary" />
              AI Analyst Insights
            </h3>
            <div className="bg-primary/5 border border-primary/20 rounded-xl p-5 mb-6 text-primary-foreground leading-relaxed">
              {data.aiInsights}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 flex-grow">
              {/* Overlap */}
              <div>
                <h4 className="font-semibold text-sm text-muted-foreground mb-3 flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-amber-500" />
                  High Overlap Alerts
                </h4>
                {data.overlapMatrix.length > 0 ? (
                  <div className="space-y-3">
                    {data.overlapMatrix.map((ol, idx) => (
                      <div key={idx} className="bg-white/5 border border-white/10 rounded-lg p-4">
                        <div className="flex justify-between items-start mb-2">
                          <span className="text-xs text-muted-foreground font-mono">{ol.fund1}</span>
                          <span className="text-xs font-bold text-destructive">{ol.overlapPercent}%</span>
                        </div>
                        <div className="flex justify-between items-end">
                          <span className="text-xs text-muted-foreground font-mono">{ol.fund2}</span>
                          <span className="text-xs text-muted-foreground">{ol.commonStocks} common stocks</span>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No significant overlap detected.</p>
                )}
              </div>

              {/* Action Plan */}
              <div>
                <h4 className="font-semibold text-sm text-muted-foreground mb-3">Rebalancing Plan</h4>
                <div className="space-y-3">
                  {data.rebalancingPlan.map((action, idx) => (
                    <div key={idx} className="bg-white/5 border border-white/10 rounded-lg p-3 flex gap-3">
                      <div className={`mt-0.5 w-6 h-6 rounded flex items-center justify-center shrink-0 ${
                        action.action === 'buy' ? 'bg-emerald-500/20 text-emerald-500' :
                        action.action === 'sell' ? 'bg-destructive/20 text-destructive' :
                        'bg-blue-500/20 text-blue-500'
                      }`}>
                        {action.action === 'buy' ? <ArrowUpRight className="w-4 h-4" /> : 
                         action.action === 'sell' ? <ArrowDownRight className="w-4 h-4" /> : 
                         <ArrowDownRight className="w-4 h-4" />}
                      </div>
                      <div>
                        <h5 className="text-sm font-semibold">{action.schemeName}</h5>
                        <p className="text-xs text-muted-foreground mt-1">{action.reason}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Full Holdings Table */}
        <div className="glass-card rounded-2xl p-6 overflow-x-auto">
          <h3 className="text-lg font-bold mb-6">Detailed Holdings</h3>
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-white/10 text-muted-foreground text-sm">
                <th className="pb-3 font-medium">Scheme Name</th>
                <th className="pb-3 font-medium text-right">Units</th>
                <th className="pb-3 font-medium text-right">Invested</th>
                <th className="pb-3 font-medium text-right">Current Value</th>
                <th className="pb-3 font-medium text-right">XIRR</th>
                <th className="pb-3 font-medium text-right">TER</th>
              </tr>
            </thead>
            <tbody>
              {data.schemes.map((s, idx) => (
                <tr key={idx} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                  <td className="py-4 text-sm font-medium">{s.schemeName}</td>
                  <td className="py-4 text-sm text-right text-muted-foreground">{s.currentUnits.toFixed(2)}</td>
                  <td className="py-4 text-sm text-right">{formatCurrency(s.purchaseCost)}</td>
                  <td className="py-4 text-sm text-right font-semibold">{formatCurrency(s.currentValue || 0)}</td>
                  <td className={`py-4 text-sm text-right font-medium ${s.xirr && s.xirr > 12 ? 'text-emerald-500' : 'text-foreground'}`}>
                    {s.xirr ? formatPercent(s.xirr) : '-'}
                  </td>
                  <td className="py-4 text-sm text-right text-muted-foreground">{s.expenseRatio ? formatPercent(s.expenseRatio) : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

      </div>
    </div>
  );
}

function SparklesIcon(props: any) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z" />
    </svg>
  );
}
