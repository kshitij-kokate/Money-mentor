import { Link } from "wouter";
import { LineChart, Calculator, MapPin, ArrowRight, ShieldCheck, Zap, TrendingUp } from "lucide-react";

export default function Home() {
  return (
    <div className="min-h-screen pt-20 pb-16">
      {/* Hero Section */}
      <section className="relative pt-24 pb-32 overflow-hidden">
        {/* Background Image & Overlay */}
        <div className="absolute inset-0 z-0">
          <img 
            src={`${import.meta.env.BASE_URL}images/hero-bg.png`}
            alt="Abstract finance background" 
            className="w-full h-full object-cover opacity-40 mix-blend-screen"
          />
          <div className="absolute inset-0 bg-gradient-to-b from-background/10 via-background/80 to-background" />
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="text-center max-w-3xl mx-auto">
            <h1 className="text-5xl md:text-7xl font-display font-extrabold tracking-tight mb-8">
              Master Your Money with <br/>
              <span className="text-gradient">AI Precision</span>
            </h1>
            
            <p className="text-lg md:text-xl text-muted-foreground mb-10 leading-relaxed">
              Upload your messy financial PDFs. Let our advanced AI instantly extract insights, analyze overlaps, optimize your taxes, and plot your exact path to early retirement.
            </p>
            
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link href="/portfolio" className="w-full sm:w-auto px-8 py-4 rounded-xl font-bold bg-primary text-primary-foreground hover:bg-primary/90 shadow-lg shadow-primary/25 hover:shadow-primary/40 hover:-translate-y-0.5 transition-all flex items-center justify-center gap-2">
                Start Portfolio X-Ray
                <ArrowRight className="w-5 h-5" />
              </Link>
              <Link href="/fire" className="w-full sm:w-auto px-8 py-4 rounded-xl font-bold bg-white/5 text-foreground border border-white/10 hover:bg-white/10 transition-all flex items-center justify-center gap-2">
                Plan Early Retirement
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10 -mt-10">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <FeatureCard 
            title="MF Portfolio X-Ray"
            description="Drop your CAMS/KFintech CAS PDF. Instantly see your true XIRR, hidden expense drags, fund overlaps, and get an AI rebalancing plan."
            icon={LineChart}
            href="/portfolio"
            color="from-blue-500/20 to-indigo-500/20"
            iconColor="text-blue-400"
          />
          <FeatureCard 
            title="Tax Wizard"
            description="Upload your Form 16. Our AI compares the Old vs New regime, finds missed 80C/80D deductions, and ranks the best tax-saving instruments for you."
            icon={Calculator}
            href="/tax"
            color="from-emerald-500/20 to-teal-500/20"
            iconColor="text-emerald-400"
          />
          <FeatureCard 
            title="FIRE Path Planner"
            description="Tell us your goals. Get a month-by-month SIP roadmap, exact asset allocation shifts over time, and know exactly when you can retire."
            icon={MapPin}
            href="/fire"
            color="from-purple-500/20 to-pink-500/20"
            iconColor="text-purple-400"
          />
        </div>
      </section>

      {/* Trust Elements */}
      <section className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 mt-32 text-center pb-20">
        <h2 className="text-2xl font-bold mb-10">Why trust MoneyMentor?</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-8">
          <div className="flex flex-col items-center gap-3">
            <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center">
              <ShieldCheck className="w-6 h-6 text-primary" />
            </div>
            <h4 className="font-semibold text-foreground">100% Private</h4>
            <p className="text-sm text-muted-foreground">Your PDFs are processed in-memory and never stored permanently on our servers.</p>
          </div>
          <div className="flex flex-col items-center gap-3">
            <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center">
              <Zap className="w-6 h-6 text-primary" />
            </div>
            <h4 className="font-semibold text-foreground">Instant Parsing</h4>
            <p className="text-sm text-muted-foreground">Our proprietary AI extracts tables from chaotic CAS formats in milliseconds.</p>
          </div>
          <div className="flex flex-col items-center gap-3">
            <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center">
              <TrendingUp className="w-6 h-6 text-primary" />
            </div>
            <h4 className="font-semibold text-foreground">Actionable Insights</h4>
            <p className="text-sm text-muted-foreground">We don't just show charts. We tell you exactly what to buy, sell, or hold.</p>
          </div>
        </div>
      </section>
    </div>
  );
}

function FeatureCard({ title, description, icon: Icon, href, color, iconColor }: any) {
  return (
    <Link href={href}>
      <div className="glass-card rounded-2xl p-8 h-full flex flex-col group cursor-pointer hover:-translate-y-1 transition-all duration-300">
        <div className={`w-14 h-14 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center mb-6 group-hover:scale-110 transition-transform`}>
          <Icon className={`w-7 h-7 ${iconColor}`} />
        </div>
        <h3 className="text-2xl font-bold text-foreground mb-3">{title}</h3>
        <p className="text-muted-foreground flex-grow leading-relaxed">{description}</p>
        <div className="mt-6 flex items-center font-semibold text-primary group-hover:gap-3 transition-all gap-2">
          Try it out <ArrowRight className="w-4 h-4" />
        </div>
      </div>
    </Link>
  );
}
