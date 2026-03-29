import { useState } from "react";
import { FileUpload } from "@/components/ui/FileUpload";
import { StatCard } from "@/components/ui/StatCard";
import { useTaxUpload } from "@/hooks/use-money-mentor";
import { formatCurrency } from "@/lib/utils";
import { type TaxAnalysisResult } from "@workspace/api-client-react";
import { CheckCircle2, XCircle, AlertTriangle, ArrowRight, BadgeInfo } from "lucide-react";

const DEMO_TAX_DATA: TaxAnalysisResult = {
  financialYear: "2024-25",
  grossSalary: 1850000,
  oldRegime: {
    grossIncome: 1850000,
    totalDeductions: 210000,
    taxableIncome: 1640000,
    taxBeforeRebate: 304500,
    rebate87a: 0,
    surcharge: 0,
    cess: 12180,
    totalTax: 316680,
    effectiveTaxRate: 17.1,
    deductionBreakdown: { "80C": 100000, "Standard": 50000, "80D": 25000, "HRA": 35000 }
  },
  newRegime: {
    grossIncome: 1850000,
    totalDeductions: 50000,
    taxableIncome: 1800000,
    taxBeforeRebate: 240000,
    rebate87a: 0,
    surcharge: 0,
    cess: 9600,
    totalTax: 249600,
    effectiveTaxRate: 13.5,
    deductionBreakdown: { "Standard": 50000 }
  },
  recommendation: "new",
  taxSavings: 67080,
  missedDeductions: [
    { section: "80C", description: "PPF, ELSS, Life Insurance", maxLimit: 150000, currentAmount: 100000, potentialSaving: 15000, instruments: ["ELSS Mutual Funds", "PPF"] },
    { section: "80CCD(1B)", description: "NPS Additional", maxLimit: 50000, currentAmount: 0, potentialSaving: 15000, instruments: ["National Pension System"] }
  ],
  taxSavingInstruments: [
    { name: "ELSS Mutual Funds", section: "80C", maxDeduction: 150000, expectedReturn: "12-15%", lockInPeriod: "3 Years", riskLevel: "high", liquidity: "medium", rank: 1 },
    { name: "NPS Tier 1", section: "80CCD(1B)", maxDeduction: 50000, expectedReturn: "9-11%", lockInPeriod: "Till age 60", riskLevel: "medium", liquidity: "low", rank: 2 }
  ],
  aiInsights: "Because your claimed deductions (₹2.1L) are relatively low for an ₹18.5L income, the New Tax Regime is significantly better for you, saving you ₹67,080. Even if you max out 80C and NPS, the New Regime still wins. Switch immediately via your employer portal."
};

export default function Tax() {
  const [data, setData] = useState<TaxAnalysisResult>(DEMO_TAX_DATA);
  const [isDemo, setIsDemo] = useState(true);
  const uploadMutation = useTaxUpload();

  const handleUpload = (base64: string, fileName: string) => {
    uploadMutation.mutate({ pdfBase64: base64, fileName }, {
      onSuccess: (res) => {
        setData(res);
        setIsDemo(false);
      },
      onError: () => {
        setTimeout(() => setIsDemo(false), 1500);
      }
    });
  };

  return (
    <div className="min-h-screen pt-24 pb-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        
        {/* Header & Upload */}
        <div className="flex flex-col lg:flex-row gap-8 justify-between items-start">
          <div className="max-w-xl">
            <h1 className="text-4xl font-display font-bold text-foreground mb-4">Tax Optimization Wizard</h1>
            <p className="text-lg text-muted-foreground mb-6">
              Upload your Form 16. We'll automatically calculate Old vs New regime, spot missed deductions, and recommend exactly what to do.
            </p>
            {isDemo && (
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded bg-primary/10 text-primary text-sm font-semibold border border-primary/20">
                <BadgeInfo className="w-4 h-4" />
                Showing Demo Data.
              </div>
            )}
          </div>
          <div className="w-full lg:w-[450px]">
            <FileUpload 
              onUpload={handleUpload} 
              isLoading={uploadMutation.isPending}
              title="Upload Form 16 (Part A & B)"
            />
          </div>
        </div>

        {/* AI Insight Hero Card */}
        <div className="glass-card rounded-2xl p-6 lg:p-8 bg-gradient-to-br from-primary/10 to-transparent border-primary/20">
          <div className="flex flex-col md:flex-row items-center justify-between gap-6">
            <div>
              <div className="flex items-center gap-2 mb-3 text-primary font-bold tracking-wide uppercase text-sm">
                <SparklesIcon className="w-5 h-5" />
                AI Recommendation
              </div>
              <h2 className="text-2xl md:text-3xl font-display font-bold text-foreground leading-tight mb-2">
                Choose the <span className="text-primary">{data.recommendation === 'new' ? 'New' : 'Old'} Tax Regime</span>
              </h2>
              <p className="text-lg text-muted-foreground max-w-2xl">
                {data.aiInsights}
              </p>
            </div>
            <div className="shrink-0 bg-primary/20 border border-primary/30 rounded-2xl p-6 text-center shadow-lg shadow-primary/10">
              <p className="text-sm font-semibold text-primary mb-1">Total Savings</p>
              <p className="text-4xl font-display font-bold text-foreground">{formatCurrency(data.taxSavings)}</p>
            </div>
          </div>
        </div>

        {/* Old vs New Comparison */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <RegimeCard 
            title="Old Tax Regime" 
            data={data.oldRegime} 
            isWinner={data.recommendation === 'old'} 
          />
          <RegimeCard 
            title="New Tax Regime" 
            data={data.newRegime} 
            isWinner={data.recommendation === 'new'} 
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Missed Deductions */}
          <div className="glass-card rounded-2xl p-6">
            <h3 className="text-lg font-bold mb-6 flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-amber-500" />
              Missed Opportunities (Old Regime)
            </h3>
            <div className="space-y-4">
              {data.missedDeductions.map((md, idx) => (
                <div key={idx} className="p-4 rounded-xl bg-amber-500/5 border border-amber-500/20">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h4 className="font-semibold text-foreground">{md.section} - {md.description}</h4>
                      <p className="text-sm text-muted-foreground mt-1">
                        Claimed: {formatCurrency(md.currentAmount)} / {formatCurrency(md.maxLimit)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-muted-foreground">Potential Tax Saving</p>
                      <p className="text-lg font-bold text-amber-500">+{formatCurrency(md.potentialSaving)}</p>
                    </div>
                  </div>
                  <div className="mt-3 pt-3 border-t border-amber-500/10 flex flex-wrap gap-2">
                    {md.instruments.map((inst, i) => (
                      <span key={i} className="px-2 py-1 text-xs rounded bg-amber-500/10 text-amber-500 font-medium">
                        {inst}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Ranked Instruments */}
          <div className="glass-card rounded-2xl p-6">
            <h3 className="text-lg font-bold mb-6">Top Ranked Instruments</h3>
            <div className="space-y-3">
              {data.taxSavingInstruments.map((inst, idx) => (
                <div key={idx} className="p-4 rounded-xl bg-white/5 border border-white/10 flex items-center justify-between hover:bg-white/10 transition-colors">
                  <div className="flex items-center gap-4">
                    <div className="w-8 h-8 rounded-full bg-primary/20 text-primary flex items-center justify-center font-bold font-mono text-sm">
                      #{inst.rank}
                    </div>
                    <div>
                      <h4 className="font-semibold text-foreground">{inst.name}</h4>
                      <div className="flex gap-3 text-xs text-muted-foreground mt-1">
                        <span>Sec {inst.section}</span>
                        <span>•</span>
                        <span>Lock-in: {inst.lockInPeriod}</span>
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-emerald-400">{inst.expectedReturn}</p>
                    <p className="text-xs text-muted-foreground uppercase mt-0.5">{inst.riskLevel} Risk</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}

function RegimeCard({ title, data, isWinner }: { title: string, data: any, isWinner: boolean }) {
  return (
    <div className={`relative glass-card rounded-2xl p-6 md:p-8 overflow-hidden transition-all duration-300 ${isWinner ? 'border-primary shadow-primary/10 shadow-xl' : 'opacity-80'}`}>
      {isWinner && (
        <div className="absolute top-0 right-0 w-32 h-32 bg-primary/20 blur-3xl rounded-full" />
      )}
      
      <div className="flex justify-between items-start mb-6 relative z-10">
        <h3 className="text-2xl font-display font-bold">{title}</h3>
        {isWinner ? (
          <div className="px-3 py-1 rounded-full bg-primary/20 text-primary text-xs font-bold uppercase flex items-center gap-1">
            <CheckCircle2 className="w-4 h-4" /> Winner
          </div>
        ) : (
          <div className="px-3 py-1 rounded-full bg-white/5 text-muted-foreground text-xs font-bold uppercase flex items-center gap-1">
            <XCircle className="w-4 h-4" /> Loser
          </div>
        )}
      </div>

      <div className="space-y-4 relative z-10">
        <div className="flex justify-between items-center py-2 border-b border-white/5">
          <span className="text-muted-foreground">Gross Income</span>
          <span className="font-medium">{formatCurrency(data.grossIncome)}</span>
        </div>
        <div className="flex justify-between items-center py-2 border-b border-white/5">
          <span className="text-muted-foreground">Total Deductions</span>
          <span className="font-medium text-amber-400">-{formatCurrency(data.totalDeductions)}</span>
        </div>
        <div className="flex justify-between items-center py-2 border-b border-white/5">
          <span className="text-muted-foreground">Taxable Income</span>
          <span className="font-semibold">{formatCurrency(data.taxableIncome)}</span>
        </div>
        <div className="mt-6 pt-4 border-t-2 border-white/10 flex justify-between items-center">
          <span className="text-lg text-foreground font-medium">Total Tax Payable</span>
          <span className={`text-3xl font-display font-bold ${isWinner ? 'text-primary' : 'text-foreground'}`}>
            {formatCurrency(data.totalTax)}
          </span>
        </div>
        <p className="text-right text-sm text-muted-foreground">Effective Rate: {data.effectiveTaxRate}%</p>
      </div>
    </div>
  );
}

function SparklesIcon(props: any) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinelinejoin="round" {...props}>
      <path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z" />
    </svg>
  );
}
