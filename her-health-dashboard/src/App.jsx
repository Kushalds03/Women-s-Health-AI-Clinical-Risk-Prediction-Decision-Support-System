import { Bell, CircleAlert, MoonStar, ShieldAlert, UserCircle2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const QUOTES = [
  "You are strong. You are capable.",
  "Your hormones don’t define you.",
  "Healing takes time. Be kind to yourself.",
  "Balanced hormones, balanced life.",
];

const INITIAL_HORMONES = {
  estrogen: 50,
  progesterone: 50,
  lh: 50,
  fsh: 50,
  insulinResistance: 30,
  thyroid: 50,
};

function scaleCurve(value, center = 50) {
  return value / center;
}

function gaussian(day, mean, spread) {
  return Math.exp(-((day - mean) ** 2) / (2 * spread ** 2));
}

function makeCycleData(hormones) {
  const eScale = scaleCurve(hormones.estrogen);
  const pScale = scaleCurve(hormones.progesterone);
  const lhScale = scaleCurve(hormones.lh);
  const fshScale = scaleCurve(hormones.fsh);

  return Array.from({ length: 28 }, (_, idx) => {
    const day = idx + 1;
    const follicularLift = gaussian(day, 12, 3.4);
    const ovulationPeak = gaussian(day, 14, 0.8);
    const lutealLift = gaussian(day, 21, 3.0);

    const estrogen = (28 + follicularLift * 36 + lutealLift * 24) * eScale;
    const progesterone = (16 + lutealLift * 52 + gaussian(day, 24, 1.9) * 8) * pScale;
    const lh = (18 + ovulationPeak * 68 + gaussian(day, 15, 1.8) * 8) * lhScale;
    const fsh = (22 + gaussian(day, 3, 2.3) * 10 + ovulationPeak * 20) * fshScale;

    return {
      day,
      Estrogen: Number(estrogen.toFixed(1)),
      Progesterone: Number(progesterone.toFixed(1)),
      LH: Number(lh.toFixed(1)),
      FSH: Number(fsh.toFixed(1)),
    };
  });
}

function evaluateHormoneState(hormones) {
  const phases = new Set();
  const risks = new Set();
  let ovulation = "Likely normal";
  let primaryAlert = "Balanced profile";

  if (hormones.estrogen < 35) {
    phases.add("Follicular Phase");
    ovulation = "No Ovulation";
    risks.add("Hypothalamic Amenorrhea");
    risks.add("Infertility");
    primaryAlert = "Low Estrogen";
  } else if (hormones.estrogen > 70) {
    phases.add("Follicular + Luteal imbalance");
    ovulation = "Irregular";
    risks.add("PMOS");
    risks.add("Endometriosis");
    primaryAlert = "High Estrogen";
  }

  if (hormones.progesterone < 35) {
    phases.add("Luteal Phase");
    ovulation = "Occurs but not sustained";
    risks.add("PMS");
    risks.add("Infertility");
    primaryAlert = "Low Progesterone";
  }

  if (hormones.lh < 35) {
    phases.add("Ovulation");
    ovulation = "Egg not released";
    risks.add("Anovulation");
    risks.add("PMOS");
    primaryAlert = "Low LH Surge";
  } else if (hormones.lh > 75) {
    phases.add("Ovulation");
    ovulation = "Disrupted";
    risks.add("PMOS");
    primaryAlert = "High LH";
  }

  if (hormones.fsh < 35) {
    phases.add("Follicular Phase");
    ovulation = "No follicle development";
    risks.add("Amenorrhea");
    primaryAlert = "Low FSH";
  } else if (hormones.fsh > 75) {
    phases.add("Follicular Phase");
    ovulation = "Poor ovarian response";
    risks.add("Premature Ovarian Failure");
    primaryAlert = "High FSH";
  }

  if (hormones.insulinResistance > 65) {
    phases.add("Follicular Phase");
    ovulation = "Blocked";
    risks.add("PMOS");
    risks.add("Type 2 Diabetes");
    primaryAlert = "High Insulin Resistance";
  }

  if (hormones.thyroid < 35 || hormones.thyroid > 65) {
    phases.add("Entire Cycle");
    ovulation = "Irregular";
    risks.add("Hypothyroidism");
    risks.add("Hyperthyroidism");
    primaryAlert = "Abnormal Thyroid";
  }

  return {
    hormoneAlert: primaryAlert,
    phaseAffected: phases.size ? Array.from(phases).join(", ") : "No major phase disruption",
    ovulation,
    risks: risks.size ? Array.from(risks) : ["No elevated risk pattern"],
  };
}

function SliderField({ label, value, onChange }) {
  return (
    <label className="space-y-2">
      <div className="flex items-center justify-between text-sm font-medium text-violet-100">
        <span>{label}</span>
        <span className="rounded-full bg-violet-900/45 px-2 py-0.5 text-xs text-violet-50">{value}</span>
      </div>
      <input
        type="range"
        min={0}
        max={100}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="h-2 w-full cursor-pointer appearance-none rounded-full bg-violet-200/35 accent-fuchsia-400"
      />
    </label>
  );
}

function App() {
  const [hormones, setHormones] = useState(INITIAL_HORMONES);
  const [quoteIndex, setQuoteIndex] = useState(0);
  const [quoteVisible, setQuoteVisible] = useState(true);

  const cycleData = useMemo(() => makeCycleData(hormones), [hormones]);
  const evaluation = useMemo(() => evaluateHormoneState(hormones), [hormones]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setQuoteVisible(false);
      window.setTimeout(() => {
        setQuoteIndex((prev) => (prev + 1) % QUOTES.length);
        setQuoteVisible(true);
      }, 220);
    }, 4000);
    return () => window.clearInterval(timer);
  }, []);

  const ovulationHealthy = !["No Ovulation", "Egg not released", "Blocked", "Irregular"].includes(
    evaluation.ovulation,
  );

  return (
    <main className="min-h-screen bg-gradient-to-br from-[#22133f] via-[#2e1d55] to-[#190f32] px-5 py-6 text-slate-100 lg:px-8">
      <div className="mx-auto flex w-full max-w-[1500px] flex-col gap-5">
        <header className="rounded-3xl border border-violet-200/15 bg-violet-100/10 p-4 shadow-2xl shadow-violet-950/35 backdrop-blur-xl transition-all">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-extrabold tracking-tight text-violet-50">Her Health</h1>
              <p className="text-sm text-violet-100/85">Understand. Balance. Thrive.</p>
            </div>
            <div className="flex items-center gap-3">
              <button className="rounded-full bg-white/15 p-2 text-violet-100 transition hover:bg-white/25">
                <Bell size={19} />
              </button>
              <div className="flex items-center gap-2 rounded-full bg-white/15 px-3 py-1.5">
                <UserCircle2 size={21} />
                <span className="text-xs font-medium">Profile</span>
              </div>
            </div>
          </div>
        </header>

        <section className="grid grid-cols-1 gap-5 lg:grid-cols-[290px_minmax(0,1fr)_330px]">
          <aside className="rounded-3xl border border-violet-200/15 bg-violet-100/10 p-4 shadow-xl shadow-violet-950/20 backdrop-blur-xl">
            <h2 className="mb-1 text-lg font-semibold text-violet-50">Hormone Controls</h2>
            <p className="mb-4 text-xs text-violet-200/80">Adjust levels to simulate cycle impact.</p>
            <div className="space-y-4">
              <SliderField
                label="Estrogen"
                value={hormones.estrogen}
                onChange={(value) => setHormones((prev) => ({ ...prev, estrogen: value }))}
              />
              <SliderField
                label="Progesterone"
                value={hormones.progesterone}
                onChange={(value) => setHormones((prev) => ({ ...prev, progesterone: value }))}
              />
              <SliderField label="LH" value={hormones.lh} onChange={(value) => setHormones((prev) => ({ ...prev, lh: value }))} />
              <SliderField label="FSH" value={hormones.fsh} onChange={(value) => setHormones((prev) => ({ ...prev, fsh: value }))} />
              <SliderField
                label="Insulin Resistance"
                value={hormones.insulinResistance}
                onChange={(value) => setHormones((prev) => ({ ...prev, insulinResistance: value }))}
              />
              <SliderField
                label="Thyroid"
                value={hormones.thyroid}
                onChange={(value) => setHormones((prev) => ({ ...prev, thyroid: value }))}
              />
            </div>
          </aside>

          <div className="rounded-3xl border border-violet-200/15 bg-violet-100/10 p-4 shadow-xl shadow-violet-950/20 backdrop-blur-xl">
            <div className="mb-2 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-violet-50">Cycle Simulation</h2>
                <p className="text-xs text-violet-200/80">Hormones across a 28-day menstrual cycle.</p>
              </div>
              <div className="rounded-full bg-violet-900/45 px-3 py-1 text-xs">Ovulation focus: Day 14</div>
            </div>
            <div className="h-[390px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={cycleData} margin={{ top: 20, right: 20, bottom: 10, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                  <XAxis dataKey="day" tick={{ fill: "#ddd6fe", fontSize: 11 }} tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: "#ddd6fe", fontSize: 11 }} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#1f123d", border: "1px solid rgba(196,181,253,0.28)", borderRadius: "14px" }}
                    labelStyle={{ color: "#faf5ff" }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <ReferenceLine
                    x={14}
                    stroke="#facc15"
                    strokeDasharray="5 5"
                    label={{ value: "Ovulation", position: "insideTopRight", fill: "#fde68a", fontSize: 11 }}
                  />
                  <Line type="monotone" dataKey="Estrogen" stroke="#67e8f9" strokeWidth={3} dot={false} animationDuration={500} />
                  <Line type="monotone" dataKey="Progesterone" stroke="#f472b6" strokeWidth={3} dot={false} animationDuration={500} />
                  <Line type="monotone" dataKey="LH" stroke="#f59e0b" strokeWidth={3} dot={false} animationDuration={500} />
                  <Line type="monotone" dataKey="FSH" stroke="#a3e635" strokeWidth={3} dot={false} animationDuration={500} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <aside className="rounded-3xl border border-violet-200/15 bg-violet-100/10 p-4 shadow-xl shadow-violet-950/20 backdrop-blur-xl">
            <h2 className="mb-3 text-lg font-semibold text-violet-50">Impact Insight</h2>
            <div
              key={`${evaluation.hormoneAlert}-${evaluation.ovulation}-${evaluation.phaseAffected}`}
              className="space-y-3 rounded-2xl border border-violet-200/20 bg-gradient-to-b from-violet-900/35 to-fuchsia-900/20 p-4 transition duration-300 ease-out hover:scale-[1.01]"
            >
              <div className="flex items-center gap-2 text-amber-300">
                <ShieldAlert size={18} />
                <p className="text-sm font-semibold">Hormone Alert</p>
              </div>
              <div className="text-sm">
                <p className="text-violet-100/85">Hormone: <span className="font-semibold text-violet-50">{evaluation.hormoneAlert}</span></p>
                <p className="text-violet-100/85">Phase Affected: <span className="font-semibold text-violet-50">{evaluation.phaseAffected}</span></p>
              </div>
              <div
                className={`flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium ${
                  ovulationHealthy ? "bg-emerald-400/20 text-emerald-200" : "bg-rose-500/20 text-rose-200"
                }`}
              >
                <CircleAlert size={16} />
                Ovulation: {evaluation.ovulation}
              </div>
              <div>
                <p className="mb-2 text-xs uppercase tracking-wide text-violet-200/70">Risk Indicators</p>
                <div className="flex flex-wrap gap-2">
                  {evaluation.risks.map((risk) => (
                    <span key={risk} className="rounded-full bg-violet-500/25 px-2.5 py-1 text-xs text-violet-100">
                      {risk}
                    </span>
                  ))}
                </div>
              </div>
            </div>
            <div className="mt-4 rounded-2xl bg-violet-950/45 p-3 text-xs text-violet-200/90">
              <p className="font-medium text-violet-100">Educational simulation only.</p>
              <p>Consult a clinician for diagnosis or treatment decisions.</p>
            </div>
          </aside>
        </section>

        <section className="rounded-3xl border border-violet-200/15 bg-gradient-to-r from-violet-200/20 to-fuchsia-200/20 p-5 shadow-xl shadow-violet-950/20 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            <MoonStar className="text-violet-200" size={20} />
            <div className="w-full">
              <p
                className={`text-center text-xl font-semibold tracking-tight text-violet-50 transition-opacity duration-300 ${
                  quoteVisible ? "opacity-100" : "opacity-0"
                }`}
              >
                {QUOTES[quoteIndex]}
              </p>
              <div className="mt-3 flex justify-center gap-2">
                {QUOTES.map((quote, idx) => (
                  <button
                    key={quote}
                    onClick={() => setQuoteIndex(idx)}
                    className={`h-2.5 rounded-full transition-all ${
                      idx === quoteIndex ? "w-6 bg-violet-100" : "w-2.5 bg-violet-100/40"
                    }`}
                    aria-label={`Show quote ${idx + 1}`}
                  />
                ))}
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}

export default App;
