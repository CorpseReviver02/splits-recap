// Splits reel: the year in ~25 s, 1080x1920. All data arrives as props from scripts/reel.py (recap.json + the chosen style);
// images and fonts come from the render's --public-dir. Silent on purpose: add audio from Instagram's licensed library.
import React from "react";
import { AbsoluteFill, Easing, Img, Sequence, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export type ReelProps = {
  colors: { bg: string; ink: string; ink2: string; accent: string; ghost: string; panel: string };
  fonts: { num: string; sans: string; numWeight: number; caps: boolean };
  backdrop: string; route?: { d: string; w: number; h: number; color: string; case: string }; hook?: string | null; hookCropped?: boolean; end?: string | null;
  year: number; prev: number; through?: string | null; unitWord: string; unit: string; total: number; prevTotal: number; pct: string;
  months: Record<string, number[]>; cumCur: number[]; cumPrev: number[]; passed?: { day: number; label: string } | null;
  efforts: { label: string; value: string; delta: string; before: string }[];
  types: { label: string; evidence: string }[];
  closer: { title: string; lead: string };
};

const loaded = new Set<string>();
const useFont = (family: string) => {
  if (!loaded.has(family)) {
    loaded.add(family);
    const h = delayRender(`font ${family}`);
    new FontFace(family, `url("${staticFile(`fonts/${family}.ttf`)}")`, { weight: "100 900" }).load()
      .then((f) => { document.fonts.add(f); continueRender(h); }).catch(() => continueRender(h));
  }
};

const fmt = (v: number) => Math.round(v).toLocaleString("en-US");
const MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
// scene boundaries in frames (30 fps)
const TRAVEL = 4 * 1080;
const S = { hook: [0, 105], race: [105, 330], line: [330, 480], prs: [480, 600], types: [600, 675], end: [675, 750] } as const;

const Fade: React.FC<{ len: number; children: React.ReactNode }> = ({ len, children }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 10, len - 10, len], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: o, padding: "220px 90px 0 70px" }}>{children}</AbsoluteFill>;
};

export const SplitsReel: React.FC<ReelProps> = (p) => {
  useFont(p.fonts.num); useFont(p.fonts.sans);
  const f = useCurrentFrame(); const { durationInFrames, fps } = useVideoConfig();
  // the backdrop drifts about 4 slides' worth in 25 s (slow enough to read the ridge), and the route draws itself just ahead of the frame
  const pan = interpolate(f, [0, durationInFrames], [0, -TRAVEL], { easing: Easing.inOut(Easing.sin) });
  const drawn = Math.min(1, (-pan + 1080 * 0.85) / 10800);
  const c = p.colors;
  const num: React.CSSProperties = { fontFamily: p.fonts.num, fontWeight: p.fonts.numWeight, color: c.ink, lineHeight: 0.92, letterSpacing: "-0.02em",
    textTransform: p.fonts.caps ? "uppercase" : "none", fontVariantNumeric: "tabular-nums lining-nums" };
  const sans: React.CSSProperties = { fontFamily: p.fonts.sans, color: c.ink2, fontSize: 40, lineHeight: 1.3 };
  const panel: React.CSSProperties = { background: c.panel, borderRadius: 36, padding: "44px 48px" };
  const seq = (k: keyof typeof S, el: React.ReactNode) => <Sequence from={S[k][0]} durationInFrames={S[k][1] - S[k][0]}><Fade len={S[k][1] - S[k][0]}>{el}</Fade></Sequence>;
  return (
    <AbsoluteFill style={{ background: c.bg }}>
      <Img src={staticFile(p.backdrop)} style={{ position: "absolute", height: 1920, width: 10800, left: pan, top: 0 }} />
      {p.route ? <svg viewBox={`0 0 ${p.route.w} ${p.route.h}`} width={10800} height={1920} style={{ position: "absolute", left: pan, top: 0 }}>
        <g fill="none" strokeLinecap="round" strokeLinejoin="round">
          <path d={p.route.d} stroke={p.route.case} strokeWidth={14} pathLength={1} strokeDasharray={`${drawn} 1`} />
          <path d={p.route.d} stroke={p.route.color} strokeWidth={8} pathLength={1} strokeDasharray={`${drawn} 1`} />
        </g></svg> : null}
      {seq("hook", <Hook p={p} num={num} sans={sans} />)}
      {seq("race", <Race p={p} num={num} sans={sans} panel={panel} />)}
      {seq("line", <Line p={p} num={num} sans={sans} panel={panel} />)}
      {seq("prs", <Prs p={p} num={num} sans={sans} panel={panel} />)}
      {seq("types", <Types p={p} num={num} sans={sans} panel={panel} fps={fps} />)}
      {seq("end", <End p={p} num={num} sans={sans} />)}
    </AbsoluteFill>
  );
};

type SP = { p: ReelProps; num: React.CSSProperties; sans: React.CSSProperties; panel?: React.CSSProperties; fps?: number };

const Hook: React.FC<SP> = ({ p, num, sans }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig();
  const v = interpolate(f, [8, 60], [0, p.total], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const up = spring({ frame: f - 20, fps, config: { damping: 18 } });
  return (<>
    <div style={{ ...sans, fontSize: 38 }}>Splits · {p.year} vs {p.prev}{p.through ? ` · to ${p.through}` : ""}</div>
    <div style={{ ...num, fontSize: 250, marginTop: 30 }}>{fmt(v)}</div>
    <div style={{ ...num, fontSize: 150, marginTop: 6 }}>{p.unitWord}.</div>
    <div style={{ ...sans, marginTop: 40, opacity: interpolate(f, [55, 70], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
      <b style={{ color: p.colors.ink }}>{p.pct}</b> on {p.prev} ({fmt(p.prevTotal)})</div>
    {p.hook ? <Img src={staticFile(p.hook)} style={{ position: "absolute", right: 40, bottom: p.hookCropped ? 0 : 330, height: p.hookCropped ? 1000 : 760,  // a photo cut at the legs stands on the frame edge
 transform: `translateY(${(1 - up) * 900}px)` }} /> : null}
  </>);
};

const Race: React.FC<SP> = ({ p, num, sans, panel }) => {
  const f = useCurrentFrame(); const len = S.race[1] - S.race[0];
  const tAt = (fr: number) => interpolate(fr, [15, len - 30], [0, 11], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const valuesAt = (t: number) => { const m = Math.floor(t), u = t - m; return Object.fromEntries(Object.entries(p.months).map(([k, a]) => [k, a[m] + (a[Math.min(m + 1, 11)] - a[m]) * u])); };
  const rankAt = (t: number) => { const v = valuesAt(t); const o = Object.keys(v).sort((a, b) => v[b] - v[a]); return Object.fromEntries(o.map((k, i) => [k, i])); };
  const t = tAt(f); const now = valuesAt(t);
  const rows = Object.keys(now).map((k) => ({ k, v: now[k] }));
  const LAG = 14;  // frames of rank history averaged: a swap takes ~0.5 s and eases in and out
  const slot = (k: string) => { let s = 0; for (let i = 0; i < LAG; i++) s += rankAt(tAt(f - i))[k]; return s / LAG; };
  const top = Math.max(...rows.map((r) => r.v), 1);
  return (<>
    <div style={{ ...num, fontSize: 96 }}>Hours, month by month</div>
    <div style={{ ...sans, marginTop: 16 }}>Running total for each sport</div>
    <div style={{ ...panel, marginTop: 50, height: 760, position: "relative" }}>
      <div style={{ ...num, fontSize: 120, position: "absolute", right: 48, bottom: 30, opacity: 0.18 }}>{MON[Math.round(t)].slice(0, 3)}</div>
      {rows.map((r) => {
        const y = slot(r.k); const lead = y < 0.5;  // the leader is whoever holds the top slot, so the colour moves with the swap
        const mid = Math.sin(Math.PI * (y - Math.floor(y)));  // 0 at rest, 1 halfway through a swap: two passing rows dim so their labels don't collide
        return (<div key={r.k} style={{ position: "absolute", left: 48, right: 48, top: 44 + y * 112, opacity: 1 - 0.45 * mid }}>
          <div style={{ ...sans, fontSize: 34, color: p.colors.ink, display: "flex", justifyContent: "space-between" }}><span>{r.k}</span><span>{fmt(r.v)} hrs</span></div>
          <div style={{ height: 30, marginTop: 10, width: `${(r.v / top) * 100}%`, background: lead ? p.colors.accent : p.colors.ink, opacity: lead ? 1 : 0.85, borderRadius: 15 }} />
        </div>);
      })}
    </div>
  </>);
};

const Line: React.FC<SP> = ({ p, num, sans, panel }) => {
  const f = useCurrentFrame(); const W = 840, H = 620;
  const top = Math.max(p.cumCur[p.cumCur.length - 1], p.cumPrev[p.cumPrev.length - 1]);
  const pt = (a: number[], i: number) => `${(i / (a.length - 1)) * W},${H - (a[i] / top) * H}`;
  const path = (a: number[]) => "M" + a.map((_, i) => pt(a, i)).join(" L");
  const draw = interpolate(f, [10, 110], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.cubic) });
  const pd = p.passed ? p.passed.day / 3 / (p.cumCur.length - 1) : 2;
  const dot = draw >= pd;
  return (<>
    <div style={{ ...num, fontSize: 96 }}>{p.year} vs {p.prev}</div>
    <div style={{ ...sans, marginTop: 16 }}>{p.unitWord[0].toUpperCase() + p.unitWord.slice(1)}, added up day by day</div>
    <div style={{ ...panel, marginTop: 50 }}>
      <svg width={W} height={H + 20} style={{ overflow: "visible" }}>
        <path d={path(p.cumPrev)} fill="none" stroke={p.colors.ghost} strokeWidth={5} />
        <path d={path(p.cumCur)} fill="none" stroke={p.colors.ink} strokeWidth={9} strokeLinejoin="round" pathLength={1} strokeDasharray={`${draw} 1`} />
        {p.passed && dot ? <circle cx={(pd) * W} cy={H - (p.cumCur[Math.round(p.passed.day / 3)] / top) * H} r={18} fill={p.colors.accent} /> : null}
      </svg>
      <div style={{ ...sans, color: p.colors.ink, marginTop: 30, opacity: dot ? 1 : 0, fontSize: 42 }}>{p.passed ? p.passed.label : ""}</div>
    </div>
  </>);
};

const Prs: React.FC<SP> = ({ p, num, sans, panel }) => {
  const f = useCurrentFrame();
  return (<>
    <div style={{ ...num, fontSize: 96 }}>Best efforts</div>
    <div style={{ ...panel, marginTop: 50 }}>
      {p.efforts.map((e, i) => {
        const o = interpolate(f, [10 + i * 14, 24 + i * 14], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return (<div key={e.label} style={{ opacity: o, transform: `translateY(${(1 - o) * 30}px)`, padding: "26px 0", display: "grid", gridTemplateColumns: "200px 1fr auto", alignItems: "baseline" }}>
          <span style={{ ...sans, fontSize: 36 }}>{e.label}</span><span style={{ ...num, fontSize: 104 }}>{e.value}</span>
          <span style={{ ...sans, color: p.colors.ink, fontSize: 38 }}>{e.delta}</span>
          <span style={{ ...sans, fontSize: 30, gridColumn: "2 / 4" }}>{e.before}</span></div>);
      })}
    </div>
  </>);
};

const Types: React.FC<SP> = ({ p, num, sans, panel, fps }) => {
  const f = useCurrentFrame();
  return (<>
    <div style={{ ...sans }}>{p.year} in two lines</div>
    {p.types.slice(0, 2).map((t, i) => {
      const s = spring({ frame: f - 6 - i * 12, fps: fps ?? 30, config: { damping: 16 } });
      return (<div key={t.label} style={{ ...panel, marginTop: 40, opacity: s, transform: `translateX(${(1 - s) * -80}px)` }}>
        <div style={{ ...num, fontSize: t.label.length > 22 ? 66 : 84 }}>{t.label}</div><div style={{ ...sans, marginTop: 14 }}>{t.evidence}</div></div>);
    })}
  </>);
};

const End: React.FC<SP> = ({ p, num, sans }) => (<>
  <div style={{ ...num, fontSize: 130 }}>{p.closer.title}</div>
  <div style={{ ...sans, marginTop: 36, color: p.colors.ink }}>{p.closer.lead}</div>
  {p.end ? <Img src={staticFile(p.end)} style={{ marginTop: 60, width: 600, height: 800, objectFit: "cover", borderRadius: 40 }} /> : null}
</>);
