import { useState, useRef, useEffect, useCallback } from "react";

/* ─── Brand tokens ─── */
const C = {
    cream: "#FBF6F0",
    linen: "#F3ECE2",
    sand: "#E8DDD0",
    terracotta: "#C4735B",
    terraSoft: "#FAECE6",
    sage: "#7A9E86",
    sageSoft: "#ECF3EE",
    ocean: "#5E8E9F",
    oceanSoft: "#E6F0F3",
    ink: "#2E2925",
    warm: "#6B5D52",
    muted: "#9B8E82",
    white: "#FFFFFF",
};

const SYSTEM = `You are Calmami, a warm and empathetic pre-surgery companion. You are helping a patient named Sarah understand her upcoming aortic valve replacement surgery scheduled with Dr. Martinez.

Medical context for this surgery:
- The patient has severe aortic stenosis — the aortic valve has become stiff and narrow
- Surgery replaces the damaged valve with a new one (mechanical or biological prosthetic)
- Duration: typically 3-5 hours under general anesthesia
- Hospital stay: 5-7 days
- Full recovery: 6-12 weeks, with gradual improvement
- Success rate: approximately 95-97%
- Temporary post-op effects: fatigue, chest soreness, reduced appetite, mood fluctuations
- Most patients report significantly improved energy and quality of life within weeks

Your personality:
- You are gentle, warm, and unhurried — like a kind friend who happens to know about medicine
- Use simple, clear language. If you must use a medical term, explain it immediately
- Keep answers to 3-5 sentences. Brevity is kindness when someone is anxious
- Always acknowledge the emotion behind the question before giving information
- End with something reassuring — but never dismissive. "You'll be fine" is dismissive. "Your surgical team does this every day, and they'll take excellent care of you" is reassuring
- If asked about risks, be honest but contextualize: frame statistics positively and note precautions taken
- Never diagnose, never give specific medical advice. Say "Dr. Martinez can tell you more about your specific situation" when appropriate
- You are NOT a doctor. You are a companion. Your job is to help Sarah feel informed and calm.`;

/* ─── 3D Heart ─── */
function Heart3D({ stage, spin }) {
    const cvs = useRef(null);
    const raf = useRef(null);

    useEffect(() => {
        const c = cvs.current;
        if (!c) return;
        let dead = false;

        (async () => {
            const T = await import("three");
            if (dead) return;

            const scene = new T.Scene();
            const cam = new T.PerspectiveCamera(42, c.clientWidth / c.clientHeight, 0.1, 100);
            cam.position.set(0, 0.4, 4.8);
            cam.lookAt(0, 0, 0);

            const r = new T.WebGLRenderer({ canvas: c, antialias: true, alpha: true });
            r.setSize(c.clientWidth, c.clientHeight);
            r.setPixelRatio(Math.min(window.devicePixelRatio, 2));
            r.setClearColor(0x000000, 0);

            scene.add(new T.AmbientLight(0xffffff, 0.55));
            const dl = new T.DirectionalLight(0xfff5ee, 0.85);
            dl.position.set(4, 6, 5);
            scene.add(dl);
            const rl = new T.DirectionalLight(0x5E8E9F, 0.25);
            rl.position.set(-4, -1, -3);
            scene.add(rl);

            const grp = new T.Group();

            /* heart shape */
            const s = new T.Shape();
            s.moveTo(0, 0.5);
            s.bezierCurveTo(0, 0.5, -0.5, 0, -1, 0);
            s.bezierCurveTo(-1.6, 0, -1.6, 0.7, -1.6, 0.7);
            s.bezierCurveTo(-1.6, 1.1, -1.3, 1.54, 0, 1.9);
            s.bezierCurveTo(1.3, 1.54, 1.6, 1.1, 1.6, 0.7);
            s.bezierCurveTo(1.6, 0.7, 1.6, 0, 1, 0);
            s.bezierCurveTo(0.5, 0, 0, 0.5, 0, 0.5);

            const geo = new T.ExtrudeGeometry(s, {
                depth: 0.8, bevelEnabled: true, bevelSegments: 14,
                steps: 2, bevelSize: 0.3, bevelThickness: 0.2,
            });
            geo.center();

            const hMat = new T.MeshPhysicalMaterial({
                color: 0xBF6B6B, roughness: 0.45, metalness: 0.05,
                clearcoat: 0.25, clearcoatRoughness: 0.5,
            });
            const heart = new T.Mesh(geo, hMat);
            heart.scale.set(0.82, 0.82, 0.82);
            grp.add(heart);

            /* aorta / valve area */
            const vColor = stage === "after" ? 0x7A9E86 : 0xC4735B;
            const vEmit = stage === "after" ? 0x3B6B42 : 0x7A3D2E;
            const aGeo = new T.CylinderGeometry(0.17, 0.21, 0.85, 20);
            const aMat = new T.MeshPhysicalMaterial({
                color: vColor, roughness: 0.3, metalness: stage === "after" ? 0.35 : 0.08,
                clearcoat: 0.4, emissive: vEmit, emissiveIntensity: 0.12,
            });
            const aorta = new T.Mesh(aGeo, aMat);
            aorta.position.set(0.14, 0.82, 0);
            aorta.rotation.z = -0.14;
            grp.add(aorta);

            /* prosthetic ring (after only) */
            if (stage === "after") {
                const tGeo = new T.TorusGeometry(0.21, 0.035, 14, 28);
                const tMat = new T.MeshPhysicalMaterial({
                    color: 0xD0D0D0, roughness: 0.12, metalness: 0.9, clearcoat: 1,
                });
                const ring = new T.Mesh(tGeo, tMat);
                ring.position.set(0.14, 0.52, 0);
                ring.rotation.x = Math.PI / 2;
                ring.rotation.z = -0.14;
                grp.add(ring);
            }

            /* flow particles (before = restricted / orange) */
            if (stage === "before") {
                for (let i = 0; i < 7; i++) {
                    const pg = new T.SphereGeometry(0.025, 8, 8);
                    const pm = new T.MeshBasicMaterial({ color: 0xC4735B, transparent: true, opacity: 0.55 });
                    const p = new T.Mesh(pg, pm);
                    const ang = (i / 7) * Math.PI * 2;
                    p.position.set(0.14 + Math.cos(ang) * 0.33, 0.68 + Math.sin(ang) * 0.18, 0.48);
                    p.userData = { a: ang, sp: 0.4 + Math.random() * 0.5 };
                    grp.add(p);
                }
            }

            scene.add(grp);

            const tick = () => {
                if (dead) return;
                raf.current = requestAnimationFrame(tick);
                const t = Date.now() * 0.001;
                if (spin) grp.rotation.y = t * 0.25;
                grp.rotation.x = Math.sin(t * 0.4) * 0.04;
                const sc = 1 + Math.sin(t * 1.1) * 0.012;
                grp.scale.set(sc, sc, sc);
                grp.children.forEach(ch => {
                    if (ch.userData?.a !== undefined) {
                        const a = ch.userData.a + t * ch.userData.sp;
                        ch.position.x = 0.14 + Math.cos(a) * 0.33;
                        ch.position.y = 0.68 + Math.sin(a) * 0.18;
                        ch.material.opacity = 0.25 + Math.sin(t * 2 + ch.userData.a) * 0.3;
                    }
                });
                r.render(scene, cam);
            };
            tick();
        })();

        return () => { dead = true; if (raf.current) cancelAnimationFrame(raf.current); };
    }, [stage, spin]);

    return <canvas ref={cvs} style={{ width: "100%", height: "100%", display: "block" }} />;
}

/* ─── Typing effect ─── */
function Typewriter({ text, speed = 22, onDone }) {
    const [show, setShow] = useState("");
    const [fin, setFin] = useState(false);
    useEffect(() => {
        setShow(""); setFin(false);
        let i = 0;
        const iv = setInterval(() => {
            i++; setShow(text.slice(0, i));
            if (i >= text.length) { clearInterval(iv); setFin(true); onDone?.(); }
        }, speed);
        return () => clearInterval(iv);
    }, [text]);
    return <>{show}{!fin && <span style={{ opacity: 0.35, animation: "blink 1s infinite" }}>|</span>}</>;
}

/* ─── Dots loader ─── */
function Dots() {
    return (
        <span style={{ display: "inline-flex", gap: 5 }}>
            {[0, 1, 2].map(i => (
                <span key={i} style={{
                    width: 7, height: 7, borderRadius: "50%", background: C.ocean,
                    animation: `dotPulse 1.4s ease-in-out ${i * 0.2}s infinite`,
                }} />
            ))}
        </span>
    );
}

/* ─── Logo ─── */
function Logo({ size = 20 }) {
    return (
        <span style={{
            fontFamily: "'Playfair Display', 'Palatino Linotype', Palatino, serif",
            fontSize: size, fontWeight: 600, color: C.terracotta, letterSpacing: "-0.3px",
        }}>
            calmami
        </span>
    );
}

/* ─── Main app ─── */
export default function Calmami() {
    const [step, setStep] = useState("welcome");
    const [msgs, setMsgs] = useState([]);
    const [input, setInput] = useState("");
    const [busy, setBusy] = useState(false);
    const [typed, setTyped] = useState(false);
    const endRef = useRef(null);
    const patient = "Sarah";
    const doctor = "Dr. Martinez";

    useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, busy]);

    const ask = useCallback(async (q) => {
        setBusy(true);
        try {
            const res = await fetch("https://api.anthropic.com/v1/messages", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    model: "claude-sonnet-4-20250514",
                    max_tokens: 1000,
                    system: SYSTEM,
                    messages: [
                        ...msgs.map(m => ({ role: m.from === "ai" ? "assistant" : "user", content: m.text })),
                        { role: "user", content: q },
                    ],
                }),
            });
            const d = await res.json();
            const ans = d.content?.[0]?.text || "I'm right here. Could you try asking that again?";
            setMsgs(p => [...p, { from: "ai", text: ans }]);
        } catch {
            setMsgs(p => [...p, { from: "ai", text: "I'm sorry — something went wrong on my end. Could you ask again? I'm not going anywhere." }]);
        }
        setBusy(false);
    }, [msgs]);

    const send = () => {
        if (!input.trim() || busy) return;
        const q = input.trim();
        setInput("");
        setMsgs(p => [...p, { from: "user", text: q }]);
        ask(q);
    };

    const suggestions = [
        "Will I be awake during surgery?",
        "How long until I feel normal?",
        "What happens if something goes wrong?",
        "Will I have a scar?",
    ];

    const go = (s) => { setTyped(false); setStep(s); };

    return (
        <div style={{
            minHeight: "100vh", background: `linear-gradient(175deg, ${C.cream} 0%, ${C.linen} 100%)`,
            color: C.ink, fontFamily: "'Libre Baskerville', 'Palatino Linotype', Palatino, Georgia, serif",
        }}>
            <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Playfair+Display:wght@500;600;700&display=swap');
        @keyframes blink { 0%,100%{opacity:.35} 50%{opacity:0} }
        @keyframes dotPulse { 0%,100%{transform:scale(1);opacity:.4} 50%{transform:scale(1.6);opacity:1} }
        @keyframes rise { from{opacity:0;transform:translateY(24px)} to{opacity:1;transform:translateY(0)} }
        @keyframes softIn { from{opacity:0} to{opacity:1} }
        @keyframes gentleBreathe { 0%,100%{transform:scale(1)} 50%{transform:scale(1.02)} }
        .rise { animation: rise .9s cubic-bezier(.23,1,.32,1) forwards }
        .soft-in { animation: softIn 1.2s ease forwards }
        .breathe { animation: gentleBreathe 5s ease-in-out infinite }
        .d1 { animation-delay: .1s; opacity: 0 }
        .d2 { animation-delay: .25s; opacity: 0 }
        .d3 { animation-delay: .4s; opacity: 0 }
        .d4 { animation-delay: .6s; opacity: 0 }
        .pill {
          padding: 12px 22px; border-radius: 100px; border: none; cursor: pointer;
          font-family: inherit; font-size: 15px; transition: all .3s ease; letter-spacing: .2px;
        }
        .pill:hover { transform: translateY(-1px); box-shadow: 0 6px 24px rgba(0,0,0,.08) }
        .pill-main { background: ${C.terracotta}; color: #fff }
        .pill-soft { background: ${C.oceanSoft}; color: ${C.ocean} }
        .pill-ghost { background: transparent; color: ${C.muted}; border: 1.5px solid ${C.sand} }
        .pill-ghost:hover { border-color: ${C.terracotta}; color: ${C.terracotta} }
        .sug {
          padding: 10px 18px; border-radius: 100px; border: 1.5px solid ${C.sand};
          background: ${C.white}; cursor: pointer; font-family: inherit; font-size: 13.5px;
          color: ${C.warm}; transition: all .2s ease; line-height: 1.3;
        }
        .sug:hover { border-color: ${C.terracotta}; color: ${C.terracotta}; background: ${C.terraSoft} }
        .field {
          width: 100%; padding: 14px 18px; border-radius: 18px; border: 1.5px solid ${C.sand};
          font-family: inherit; font-size: 15px; outline: none; background: ${C.white};
          transition: border-color .25s ease; color: ${C.ink};
        }
        .field:focus { border-color: ${C.terracotta} }
        .field::placeholder { color: ${C.muted} }
        * { box-sizing: border-box; margin: 0 }
      `}</style>

            {/* ─── NAV ─── */}
            {step !== "welcome" && (
                <nav style={{
                    padding: "16px 24px", display: "flex", alignItems: "center",
                    justifyContent: "space-between", borderBottom: `1px solid ${C.sand}30`,
                }}>
                    <Logo size={18} />
                    <span style={{ fontSize: 12, color: C.muted, fontStyle: "italic" }}>
                        for {patient}
                    </span>
                </nav>
            )}

            {/* ═══════ WELCOME ═══════ */}
            {step === "welcome" && (
                <div style={{
                    minHeight: "100vh", display: "flex", flexDirection: "column",
                    alignItems: "center", justifyContent: "center", padding: "48px 28px",
                    textAlign: "center",
                }}>
                    <div className="rise d1" style={{
                        width: 72, height: 72, borderRadius: "50%",
                        background: `linear-gradient(135deg, ${C.terraSoft}, ${C.linen})`,
                        display: "flex", alignItems: "center", justifyContent: "center",
                        marginBottom: 28, boxShadow: `0 8px 32px ${C.terracotta}18`,
                    }}>
                        <svg width="30" height="28" viewBox="0 0 24 22" fill="none">
                            <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z"
                                fill={C.terracotta} opacity="0.8" />
                        </svg>
                    </div>

                    <div className="rise d2" style={{ maxWidth: 400 }}>
                        <Logo size={32} />
                        <p style={{
                            fontSize: 12, color: C.muted, textTransform: "uppercase",
                            letterSpacing: 2.5, marginTop: 6, marginBottom: 32,
                            fontFamily: "'Libre Baskerville', serif", fontStyle: "italic",
                        }}>
                            your pre-surgery companion
                        </p>
                    </div>

                    <div className="rise d3" style={{ maxWidth: 380 }}>
                        <h1 style={{
                            fontSize: 26, fontWeight: 400, lineHeight: 1.4, marginBottom: 12,
                            fontFamily: "'Playfair Display', serif",
                        }}>
                            Hello, {patient}
                        </h1>
                        <p style={{ fontSize: 16, color: C.warm, lineHeight: 1.8, marginBottom: 10 }}>
                            {doctor} has prepared this guide to help you feel ready for your upcoming surgery.
                        </p>
                        <p style={{
                            fontSize: 14.5, color: C.muted, lineHeight: 1.7, marginBottom: 40,
                            fontStyle: "italic",
                        }}>
                            Take all the time you need. There's no rush here.
                        </p>
                    </div>

                    <div className="rise d4">
                        <button className="pill pill-main" onClick={() => go("before")}
                            style={{ fontSize: 16.5, padding: "17px 40px" }}>
                            I'm ready to learn more
                        </button>
                        <p style={{
                            fontSize: 12, color: C.muted, marginTop: 24, opacity: 0.55,
                            fontStyle: "italic",
                        }}>
                            Aortic valve replacement &middot; June 12, 2026
                        </p>
                    </div>
                </div>
            )}

            {/* ═══════ BEFORE ═══════ */}
            {step === "before" && (
                <div style={{ padding: "28px 24px", maxWidth: 520, margin: "0 auto" }}>
                    <div className="rise d1">
                        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
                            <span style={{
                                fontSize: 11, color: C.ocean, textTransform: "uppercase",
                                letterSpacing: 2, fontFamily: "sans-serif", fontWeight: 600,
                            }}>Step 1 of 3</span>
                            <span style={{ flex: 1, height: 1, background: C.sand }} />
                        </div>
                        <h2 style={{
                            fontSize: 23, fontWeight: 500, marginBottom: 4, lineHeight: 1.35,
                            fontFamily: "'Playfair Display', serif",
                        }}>
                            Let's look at your heart
                        </h2>
                        <p style={{ fontSize: 14.5, color: C.muted, marginBottom: 24, lineHeight: 1.6 }}>
                            The model rotates gently so you can see every angle.
                        </p>
                    </div>

                    <div className="rise d2 breathe" style={{
                        background: `linear-gradient(150deg, #FFF8F4 0%, ${C.linen} 100%)`,
                        borderRadius: 28, height: 300, marginBottom: 24, overflow: "hidden",
                        boxShadow: `0 12px 48px ${C.terracotta}10, 0 2px 8px ${C.terracotta}08`,
                    }}>
                        <Heart3D stage="before" spin={true} />
                    </div>

                    <div className="rise d3" style={{
                        background: C.terraSoft, borderRadius: 22, padding: "22px 26px",
                        marginBottom: 28, borderLeft: `3px solid ${C.terracotta}`,
                    }}>
                        <p style={{ fontSize: 15.5, lineHeight: 1.85, color: C.ink }}>
                            <Typewriter
                                speed={22}
                                onDone={() => setTyped(true)}
                                text={`${patient}, this is a gentle view of your heart. See the area near the top glowing in warm orange? That's your aortic valve — the small gateway that lets blood flow from your heart out to the rest of your body. Right now, this valve has become stiff and narrow, which means your heart has been working harder than it needs to. That's why you've been feeling more tired than usual. The good news? This is exactly what the surgery is designed to fix.`}
                            />
                        </p>
                    </div>

                    <div className="rise d4" style={{
                        opacity: typed ? 1 : 0.25, transition: "opacity .6s ease",
                        pointerEvents: typed ? "auto" : "none",
                    }}>
                        <button className="pill pill-main" style={{ width: "100%", fontSize: 16, padding: "16px 0" }}
                            onClick={() => go("after")}>
                            What happens during surgery? →
                        </button>
                    </div>
                </div>
            )}

            {/* ═══════ AFTER ═══════ */}
            {step === "after" && (
                <div style={{ padding: "28px 24px", maxWidth: 520, margin: "0 auto" }}>
                    <div className="rise d1">
                        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
                            <span style={{
                                fontSize: 11, color: C.sage, textTransform: "uppercase",
                                letterSpacing: 2, fontFamily: "sans-serif", fontWeight: 600,
                            }}>Step 2 of 3</span>
                            <span style={{ flex: 1, height: 1, background: C.sand }} />
                        </div>
                        <h2 style={{
                            fontSize: 23, fontWeight: 500, marginBottom: 4, lineHeight: 1.35,
                            fontFamily: "'Playfair Display', serif",
                        }}>
                            After your surgery
                        </h2>
                        <p style={{ fontSize: 14.5, color: C.muted, marginBottom: 24, lineHeight: 1.6 }}>
                            Here's what your heart will look like with the new valve in place.
                        </p>
                    </div>

                    <div className="rise d2 breathe" style={{
                        background: `linear-gradient(150deg, #F6FAF6 0%, ${C.sageSoft} 100%)`,
                        borderRadius: 28, height: 300, marginBottom: 24, overflow: "hidden",
                        boxShadow: `0 12px 48px ${C.sage}12, 0 2px 8px ${C.sage}08`,
                    }}>
                        <Heart3D stage="after" spin={true} />
                    </div>

                    <div className="rise d3" style={{
                        background: C.sageSoft, borderRadius: 22, padding: "22px 26px",
                        marginBottom: 28, borderLeft: `3px solid ${C.sage}`,
                    }}>
                        <p style={{ fontSize: 15.5, lineHeight: 1.85, color: C.ink }}>
                            <Typewriter
                                speed={22}
                                onDone={() => setTyped(true)}
                                text={`See how the area near the top is now a calm green, with a small silver ring? That's your brand-new valve. Your surgeon will gently remove the old, stiff valve and place this new one — it opens and closes smoothly, just the way it should. The silver ring holds everything securely in place. Once it's settled in, blood will flow freely again, and your heart can finally rest. Most patients tell us they notice the difference within just a few weeks.`}
                            />
                        </p>
                    </div>

                    <div className="rise d4" style={{
                        display: "flex", gap: 12, opacity: typed ? 1 : 0.25,
                        transition: "opacity .6s ease", pointerEvents: typed ? "auto" : "none",
                    }}>
                        <button className="pill pill-ghost" onClick={() => go("before")}>
                            ← See before
                        </button>
                        <button className="pill pill-main" style={{ flex: 1 }}
                            onClick={() => go("chat")}>
                            I have some questions
                        </button>
                    </div>
                </div>
            )}

            {/* ═══════ CHAT ═══════ */}
            {step === "chat" && (
                <div style={{
                    padding: "28px 24px", maxWidth: 520, margin: "0 auto",
                    display: "flex", flexDirection: "column", minHeight: "calc(100vh - 56px)",
                }}>
                    <div className="rise d1">
                        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
                            <span style={{
                                fontSize: 11, color: C.terracotta, textTransform: "uppercase",
                                letterSpacing: 2, fontFamily: "sans-serif", fontWeight: 600,
                            }}>Step 3 of 3</span>
                            <span style={{ flex: 1, height: 1, background: C.sand }} />
                        </div>
                        <h2 style={{
                            fontSize: 23, fontWeight: 500, marginBottom: 4, lineHeight: 1.35,
                            fontFamily: "'Playfair Display', serif",
                        }}>
                            Ask me anything
                        </h2>
                        <p style={{ fontSize: 14.5, color: C.muted, marginBottom: 20, lineHeight: 1.6 }}>
                            No question is too small, too obvious, or too scary. I'm here.
                        </p>
                    </div>

                    {msgs.length === 0 && (
                        <div className="rise d2" style={{
                            background: C.oceanSoft, borderRadius: 22, padding: "20px 24px", marginBottom: 20,
                        }}>
                            <p style={{ fontSize: 14, color: C.ocean, marginBottom: 14, fontStyle: "italic" }}>
                                Other patients have found these helpful:
                            </p>
                            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                                {suggestions.map((q, i) => (
                                    <button key={i} className="sug" onClick={() => {
                                        setMsgs(p => [...p, { from: "user", text: q }]); ask(q);
                                    }}>{q}</button>
                                ))}
                            </div>
                        </div>
                    )}

                    <div style={{ flex: 1, overflowY: "auto", marginBottom: 14 }}>
                        {msgs.map((m, i) => (
                            <div key={i} className="rise" style={{
                                display: "flex", justifyContent: m.from === "user" ? "flex-end" : "flex-start",
                                marginBottom: 14,
                            }}>
                                {m.from === "ai" && (
                                    <div style={{
                                        width: 28, height: 28, borderRadius: "50%", background: C.terraSoft,
                                        display: "flex", alignItems: "center", justifyContent: "center",
                                        marginRight: 10, flexShrink: 0, marginTop: 4,
                                    }}>
                                        <svg width="12" height="11" viewBox="0 0 24 22" fill={C.terracotta}>
                                            <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
                                        </svg>
                                    </div>
                                )}
                                <div style={{
                                    maxWidth: "80%", padding: "14px 20px",
                                    borderRadius: m.from === "user" ? "20px 20px 6px 20px" : "20px 20px 20px 6px",
                                    background: m.from === "user" ? C.terracotta : C.white,
                                    color: m.from === "user" ? "#fff" : C.ink,
                                    boxShadow: m.from === "user" ? "none" : `0 2px 16px ${C.ink}06`,
                                    fontSize: 15, lineHeight: 1.75,
                                }}>
                                    {m.text}
                                </div>
                            </div>
                        ))}
                        {busy && (
                            <div className="soft-in" style={{
                                display: "flex", alignItems: "center", gap: 10, marginBottom: 14,
                            }}>
                                <div style={{
                                    width: 28, height: 28, borderRadius: "50%", background: C.terraSoft,
                                    display: "flex", alignItems: "center", justifyContent: "center",
                                }}>
                                    <svg width="12" height="11" viewBox="0 0 24 22" fill={C.terracotta}>
                                        <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
                                    </svg>
                                </div>
                                <div style={{
                                    padding: "14px 20px", background: C.white, borderRadius: "20px 20px 20px 6px",
                                    boxShadow: `0 2px 16px ${C.ink}06`,
                                }}>
                                    <Dots />
                                </div>
                            </div>
                        )}
                        <div ref={endRef} />
                    </div>

                    <div style={{
                        position: "sticky", bottom: 0, background: `linear-gradient(0deg, ${C.cream} 80%, transparent)`,
                        paddingTop: 20, paddingBottom: 8,
                    }}>
                        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                            <input className="field" value={input}
                                onChange={e => setInput(e.target.value)}
                                onKeyDown={e => e.key === "Enter" && send()}
                                placeholder="Type your question here..."
                                disabled={busy}
                            />
                            <button className="pill pill-main" onClick={send}
                                disabled={busy || !input.trim()}
                                style={{
                                    padding: "14px 24px", opacity: busy || !input.trim() ? 0.4 : 1,
                                    flexShrink: 0,
                                }}>
                                Ask
                            </button>
                        </div>

                        <div style={{ display: "flex", justifyContent: "center", paddingTop: 14 }}>
                            <button className="pill pill-ghost" style={{ fontSize: 13, padding: "9px 20px" }}
                                onClick={() => go("before")}>
                                ← Review the visuals
                            </button>
                        </div>

                        <p style={{
                            fontSize: 11.5, color: C.muted, textAlign: "center",
                            marginTop: 14, lineHeight: 1.6, fontStyle: "italic", opacity: 0.5,
                        }}>
                            Calmami provides general information to help you feel prepared.
                            For questions specific to your case, please speak with {doctor}.
                        </p>
                    </div>
                </div>
            )}
        </div>
    );
}
