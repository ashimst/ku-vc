import React, { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import lifecycleHtml from './vc-lifecycle-widget.html';
import vcToVpHtml from './vc-to-vp-widget.html';
import injiArchHtml from './inji-arch-widget.html';
import twoDidsHtml from './two-dids-widget.html';
import hospitalAiVcHtml from './hospital-ai-vc-widget.html';
import digiLockerArchHtml from './digilocker-arch-widget.html';
import {
  ChevronLeft,
  ChevronRight,
  Grid,
  Maximize2,
  Minimize2,
  ShieldCheck,
  ShieldAlert,
  FileText,
  FileWarning,
  Server,
  Lock,
  Key,
  Database,
  Building2,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  QrCode,
  Smartphone,
  Globe,
  WifiOff,
  Eye,
  EyeOff,
  Bluetooth,
  ScanFace,
  ArrowRight,
  RotateCcw,
  Terminal,
  HeartPulse,
  Stethoscope,
  Plane,
  Award,
  X,
  Check,
  Sparkles,
  Microscope,
  Users,
  CreditCard,
  Layers,
  Compass,
} from 'lucide-react';

// ============================================================================
// MOTION PRESETS — Snappy, Energetic Spring Physics
// ============================================================================
const slideVariants = {
  enter: (direction) => ({
    x: direction > 0 ? 64 : -64,
    opacity: 0,
    scale: 0.985,
  }),
  center: {
    x: 0,
    opacity: 1,
    scale: 1,
    transition: { type: 'spring', stiffness: 320, damping: 28, mass: 0.85 },
  },
  exit: (direction) => ({
    x: direction > 0 ? -64 : 64,
    opacity: 0,
    scale: 0.985,
    transition: { duration: 0.18, ease: [0.4, 0, 1, 1] },
  }),
};

const cardSpring = (delay = 0) => ({
  initial: { opacity: 0, y: 16, scale: 0.98 },
  animate: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: 'spring', stiffness: 330, damping: 26, delay },
  },
});

// ============================================================================
// COLOR-CODED SECTION ACCENTS
// ============================================================================
const ACCENTS = {
  blue: {
    pill: 'bg-blue-50 text-blue-700 border-blue-200',
    dot: 'bg-blue-600',
    iconBox: 'bg-blue-600 text-white shadow-blue-500/25',
    softBox: 'bg-blue-50/90 border-blue-200 text-blue-950',
    ring: 'border-blue-500 ring-2 ring-blue-500/20',
    text: 'text-blue-600',
    hex: '#2563EB',
  },
  emerald: {
    pill: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    dot: 'bg-emerald-600',
    iconBox: 'bg-emerald-600 text-white shadow-emerald-500/25',
    softBox: 'bg-emerald-50/90 border-emerald-200 text-emerald-950',
    ring: 'border-emerald-500 ring-2 ring-emerald-500/20',
    text: 'text-emerald-600',
    hex: '#059669',
  },
  violet: {
    pill: 'bg-violet-50 text-violet-700 border-violet-200',
    dot: 'bg-violet-600',
    iconBox: 'bg-violet-600 text-white shadow-violet-500/25',
    softBox: 'bg-violet-50/90 border-violet-200 text-violet-950',
    ring: 'border-violet-500 ring-2 ring-violet-500/20',
    text: 'text-violet-600',
    hex: '#7C3AED',
  },
  coral: {
    pill: 'bg-orange-50 text-orange-700 border-orange-200',
    dot: 'bg-orange-600',
    iconBox: 'bg-orange-600 text-white shadow-orange-500/25',
    softBox: 'bg-orange-50/90 border-orange-200 text-orange-950',
    ring: 'border-orange-500 ring-2 ring-orange-500/20',
    text: 'text-orange-600',
    hex: '#EA580C',
  },
  indigo: {
    pill: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    dot: 'bg-indigo-600',
    iconBox: 'bg-indigo-600 text-white shadow-indigo-500/25',
    softBox: 'bg-indigo-50/90 border-indigo-200 text-indigo-950',
    ring: 'border-indigo-500 ring-2 ring-indigo-500/20',
    text: 'text-indigo-600',
    hex: '#4F46E5',
  },
};

// Reusable Slide Header with Top-Left Pill Badge
function SlideHeader({ badge, headline, subline, accent = 'blue' }) {
  const palette = ACCENTS[accent] || ACCENTS.blue;
  return (
    <div className="mb-5 shrink-0">
      <div
        className={`inline-flex items-center gap-2 px-3.5 py-1 rounded-full border text-xs font-mono font-bold uppercase tracking-wider mb-2.5 shadow-sm bg-white/95 ${palette.pill}`}
      >
        <span className="relative flex h-2 w-2">
          <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${palette.dot}`} />
          <span className={`relative inline-flex rounded-full h-2 w-2 ${palette.dot}`} />
        </span>
        <span>{badge}</span>
      </div>
      <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 leading-tight">
        {headline}
      </h2>
      {subline && <p className="mt-1.5 text-sm sm:text-base text-slate-600">{subline}</p>}
    </div>
  );
}

// ============================================================================
// SLIDE 1: TITLE & 5-QUESTION ROADMAP ("Overview")
// ============================================================================
function Slide1({ goToSlide }) {
  const roadmap = [
    {
      q: 'Q1',
      title: 'What are INJI & DigiLocker?',
      desc: 'Open-source VC toolkit vs. national document locker.',
      target: 3,
      accent: 'emerald',
    },
    {
      q: 'Q2',
      title: 'Applications in VCs',
      desc: 'Offline privacy checks & side-by-side comparison.',
      target: 5,
      accent: 'violet',
    },
    {
      q: 'Q3',
      title: 'Health Sector Work',
      desc: 'Four practical clinical & public-health workflows.',
      target: 7,
      accent: 'coral',
    },
    {
      q: 'Q4',
      title: 'KU Research Tracks',
      desc: 'Five computer science + healthcare research areas.',
      target: 8,
      accent: 'indigo',
    },
    {
      q: 'Q5',
      title: 'VC + Health Use Case',
      desc: 'Portable fitness & referral pipeline step by step.',
      target: 9,
      accent: 'coral',
    },
  ];

  return (
    <div className="h-full flex flex-col justify-between py-1">
      {/* Top Hero */}
      <div className="flex flex-col items-start">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ type: 'spring', stiffness: 320, damping: 24 }}
          className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white border border-blue-200 text-blue-700 text-xs font-mono font-bold uppercase tracking-wider mb-5 shadow-sm"
        >
          <Sparkles className="w-3.5 h-3.5 text-orange-500" />
          Overview · Five-Question Briefing
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ type: 'spring', stiffness: 280, damping: 26, delay: 0.05 }}
          className="text-4xl sm:text-5xl lg:text-[56px] font-extrabold tracking-tight leading-[1.08] text-slate-900 max-w-4xl"
        >
          Verifiable Credentials in{' '}
          <span className="bg-gradient-to-r from-blue-600 via-emerald-600 to-orange-500 bg-clip-text text-transparent">
            Healthcare
          </span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ type: 'spring', stiffness: 280, damping: 26, delay: 0.12 }}
          className="mt-4 text-base sm:text-xl text-slate-600 max-w-3xl leading-relaxed"
        >
          MOSIP Inji, DigiLocker, Health Sector Opportunities &amp; Research Directions for KU
        </motion.p>
      </div>

      {/* 5-Step Clickable Roadmap */}
      <div className="mt-6">
        <div className="flex items-center justify-between mb-3">
          <span className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
            Presentation Roadmap — Click any card to jump directly
          </span>
          <span className="hidden sm:inline-flex items-center gap-1.5 text-xs font-mono text-slate-500">
            <Compass className="w-3.5 h-3.5 text-blue-600" />
            Standards → Platforms → Health → Research → Pipeline
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
          {roadmap.map((item, idx) => {
            const p = ACCENTS[item.accent];
            return (
              <motion.button
                key={item.q}
                {...cardSpring(0.16 + idx * 0.05)}
                whileHover={{ y: -5, scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={() => goToSlide(item.target)}
                className="rounded-2xl bg-white border border-slate-200 hover:border-slate-300 shadow-sm hover:shadow-md p-4 text-left flex flex-col justify-between transition-all cursor-pointer group"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-mono font-extrabold border ${p.pill}`}>
                      {item.q}
                    </span>
                    <ArrowRight className={`w-4 h-4 ${p.text} opacity-50 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all`} />
                  </div>
                  <h3 className="text-sm sm:text-base font-extrabold text-slate-900 leading-snug mb-1.5">
                    {item.title}
                  </h3>
                  <p className="text-xs text-slate-600 leading-relaxed">{item.desc}</p>
                </div>
                <div className={`mt-4 h-1 w-10 rounded-full ${p.dot} opacity-75 group-hover:w-full transition-all duration-300`} />
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Bottom Standards Reference Strip */}
      <div className="mt-5 pt-3 border-t border-slate-200/80 flex flex-wrap items-center justify-between gap-2 text-xs font-mono text-slate-500">
        <span>Progressive flow inspired by W3C VC Data Model &amp; docs.inji.io</span>
        <span>Press → or Space to begin</span>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 2: WHY VERIFIABLE CREDENTIALS? ("Foundations")
// ============================================================================
function Slide2() {
  const cards = [
    {
      step: '01',
      title: 'Paper & Cards',
      icon: FileText,
      isVC: false,
      iconCls: 'bg-slate-100 text-slate-600',
      tag: 'Easy to Forge',
      tagCls: 'bg-slate-100 text-slate-600',
      sentence: 'Physical stamps and laminated cards are easy to counterfeit and impossible to verify remotely.',
    },
    {
      step: '02',
      title: 'Scanned PDFs',
      icon: FileWarning,
      isVC: false,
      iconCls: 'bg-orange-100 text-orange-600',
      tag: 'Editable in Seconds',
      tagCls: 'bg-orange-50 text-orange-700',
      sentence: 'Anyone can alter dates or text in a PDF, forcing verifiers to call or email the issuer.',
    },
    {
      step: '03',
      title: 'Live Server APIs',
      icon: Server,
      isVC: false,
      iconCls: 'bg-violet-100 text-violet-700',
      tag: 'Online & Tracked',
      tagCls: 'bg-violet-50 text-violet-700',
      sentence: 'Querying an issuer database breaks without internet and lets the issuer track every check.',
    },
    {
      step: '04',
      title: 'Verifiable Credentials',
      icon: ShieldCheck,
      isVC: true,
      iconCls: 'bg-emerald-600 text-white shadow-md shadow-emerald-500/25',
      tag: 'W3C Open Standard',
      tagCls: 'bg-emerald-50 text-emerald-700 border border-emerald-200',
      sentence: 'Cryptographically signed data that is tamper-proof, offline-ready, and controlled by the user.',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Foundations · The Problem"
        headline="Paper and PDFs are easy to forge; live APIs break offline. Verifiable Credentials fix both."
        subline="Every traditional credential forces a trade-off between fraud risk and constant server connectivity."
        accent="blue"
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 flex-1 items-stretch">
        {cards.map((c, idx) => {
          const Icon = c.icon;
          return (
            <motion.div
              key={c.title}
              {...cardSpring(idx * 0.07)}
              whileHover={{ y: -5 }}
              className={`rounded-2xl p-6 flex flex-col justify-between bg-white border shadow-sm transition-all ${c.isVC
                ? 'border-emerald-400 ring-2 ring-emerald-500/20 shadow-lg shadow-emerald-500/10'
                : 'border-slate-200 hover:border-blue-300'
                }`}
            >
              <div>
                <div className="flex items-center justify-between mb-5">
                  <div className={`p-3 rounded-xl ${c.iconCls}`}>
                    <Icon className="w-6 h-6" />
                  </div>
                  <span className="font-mono text-xs font-extrabold text-slate-400">{c.step}</span>
                </div>

                <h3 className="text-xl font-extrabold text-slate-900 mb-3">{c.title}</h3>
                <p className={`text-sm sm:text-base leading-relaxed ${c.isVC ? 'text-slate-800 font-medium' : 'text-slate-600'}`}>
                  {c.sentence}
                </p>
              </div>

              <div className="mt-6 pt-4 border-t border-slate-100">
                <span className={`inline-block text-xs font-mono font-bold px-3 py-1 rounded-full ${c.tagCls}`}>
                  {c.tag}
                </span>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 3: HOW A VC WORKS — THE TRUST TRIANGLE ("Foundations")
// ============================================================================
function Slide3() {
  const [selected, setSelected] = useState('holder');

  const roles = {
    issuer: {
      title: 'Issuer',
      accent: 'blue',
      explanation: 'Creates the credential, signs it with a private cryptographic key, and hands it to the holder.',
      example: 'University Registrar, Accredited Hospital, or Government Ministry',
      flow: 'Sends signed VC to Holder · Publishes public key to the VDR',
    },
    holder: {
      title: 'Holder',
      accent: 'emerald',
      explanation: 'Stores the signed credential on a phone wallet or printed QR code and chooses who can see it.',
      example: 'Citizen, Student, or Patient carrying their own record',
      flow: 'Receives VC from Issuer · Presents proof to Verifier',
    },
    verifier: {
      title: 'Verifier',
      accent: 'violet',
      explanation: 'Checks the digital signature and revocation list using public keys—never calling the issuer.',
      example: 'Employer, Referral Clinic, Pharmacy, or Embassy Desk',
      flow: 'Reads public key from VDR · Verifies credential in < 1 second',
    },
    vdr: {
      title: 'Verifiable Data Registry (VDR)',
      accent: 'coral',
      explanation: 'A shared public directory of issuer public keys and revocation lists—holding zero personal data.',
      example: 'Public HTTPS domain (did:web) or National Health Trust Registry',
      flow: 'Lets Verifiers trust Issuers without any live phone-home',
    },
  };

  const active = roles[selected];
  const palette = ACCENTS[active.accent];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Foundations · W3C Trust Triangle"
        headline="Anyone can verify a credential without calling the issuer."
        subline="Click any of the four nodes below to see how trust flows with zero personal data in the registry."
        accent="blue"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 items-center">
        {/* Interactive SVG Trust Triangle */}
        <div className="lg:col-span-7 rounded-2xl bg-white border border-slate-200 shadow-sm p-4 h-full flex items-center justify-center">
          <svg viewBox="0 0 540 340" className="w-full h-full max-h-[370px]">
            {/* VDR Lookup Connectors */}
            <line
              x1="120" y1="210" x2="232" y2="96"
              stroke={selected === 'issuer' || selected === 'vdr' ? '#EA580C' : '#CBD5E1'}
              strokeWidth={selected === 'issuer' || selected === 'vdr' ? 3 : 2}
              strokeDasharray="6 5"
            />
            <text x="128" y="142" fill="#64748B" fontSize="11" fontFamily="monospace" fontWeight="600">
              Publishes Key
            </text>

            <line
              x1="420" y1="210" x2="308" y2="96"
              stroke={selected === 'verifier' || selected === 'vdr' ? '#7C3AED' : '#CBD5E1'}
              strokeWidth={selected === 'verifier' || selected === 'vdr' ? 3 : 2}
              strokeDasharray="6 5"
            />
            <text x="342" y="142" fill="#64748B" fontSize="11" fontFamily="monospace" fontWeight="600">
              Checks Key
            </text>

            {/* Issuance Arrow: Issuer -> Holder */}
            <line x1="168" y1="235" x2="210" y2="235" stroke="#2563EB" strokeWidth="3.5" />
            <polygon points="208,229 220,235 208,241" fill="#2563EB" />
            <motion.circle
              r="5.5"
              fill="#2563EB"
              animate={{ cx: [168, 214] }}
              transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
              cy="235"
            />
            <text x="188" y="218" textAnchor="middle" fill="#2563EB" fontSize="11" fontWeight="800">
              1. Issue
            </text>

            {/* Presentation Arrow: Holder -> Verifier */}
            <line x1="322" y1="235" x2="364" y2="235" stroke="#059669" strokeWidth="3.5" />
            <polygon points="362,229 374,235 362,241" fill="#059669" />
            <motion.circle
              r="5.5"
              fill="#059669"
              animate={{ cx: [322, 368] }}
              transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut', delay: 0.4 }}
              cy="235"
            />
            <text x="346" y="218" textAnchor="middle" fill="#059669" fontSize="11" fontWeight="800">
              2. Present
            </text>

            {/* No Phone-Home Banner */}
            <line x1="115" y1="305" x2="425" y2="305" stroke="#EA580C" strokeWidth="1.5" strokeDasharray="5 5" opacity="0.65" />
            <text x="270" y="324" textAnchor="middle" fill="#EA580C" fontSize="11" fontFamily="monospace" fontWeight="700">
              ✕ Verifier never calls Issuer (Works Offline &amp; Private)
            </text>

            {/* Clickable SVG Nodes */}
            {[
              { id: 'vdr', x: 138, y: 34, w: 264, h: 62, title: 'Verifiable Data Registry (VDR)', sub: 'Public Keys & Revocation Lists · Zero PII', fill: '#FFF7ED', stroke: '#EA580C', text: '#C2410C' },
              { id: 'issuer', x: 34, y: 204, w: 132, h: 62, title: 'Issuer', sub: 'Signs Credential', fill: '#EFF6FF', stroke: '#2563EB', text: '#1D4ED8' },
              { id: 'holder', x: 222, y: 204, w: 98, h: 62, title: 'Holder', sub: 'Wallet / QR', fill: '#ECFDF5', stroke: '#059669', text: '#047857' },
              { id: 'verifier', x: 376, y: 204, w: 132, h: 62, title: 'Verifier', sub: 'Checks Proof', fill: '#F5F3FF', stroke: '#7C3AED', text: '#6D28D9' },
            ].map((node) => {
              const isSelected = selected === node.id;
              return (
                <g key={node.id} onClick={() => setSelected(node.id)} className="cursor-pointer">
                  <rect
                    x={node.x}
                    y={node.y}
                    width={node.w}
                    height={node.h}
                    rx="16"
                    fill={isSelected ? node.fill : '#FFFFFF'}
                    stroke={isSelected ? node.stroke : '#CBD5E1'}
                    strokeWidth={isSelected ? 3 : 1.75}
                  />
                  <text
                    x={node.x + node.w / 2}
                    y={node.y + 27}
                    textAnchor="middle"
                    fill={isSelected ? node.text : '#0F172A'}
                    fontSize="13.5"
                    fontWeight="800"
                  >
                    {node.title}
                  </text>
                  <text
                    x={node.x + node.w / 2}
                    y={node.y + 46}
                    textAnchor="middle"
                    fill="#64748B"
                    fontSize="10.5"
                    fontWeight="500"
                  >
                    {node.sub}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Right Detail Panel */}
        <div className="lg:col-span-5 flex flex-col justify-center gap-4">
          <motion.div
            key={selected}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 320, damping: 25 }}
            className="rounded-2xl bg-white border border-slate-200 shadow-sm p-6"
          >
            <span className={`inline-block text-xs font-mono font-bold uppercase px-3 py-1 rounded-full border ${palette.pill}`}>
              Selected Role
            </span>
            <h3 className="text-2xl font-extrabold text-slate-900 mt-3 mb-2">{active.title}</h3>
            <p className="text-base text-slate-700 leading-relaxed mb-5">{active.explanation}</p>

            <div className="space-y-3">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-[11px] font-mono font-bold uppercase text-slate-400 mb-0.5">Everyday Example</div>
                <div className="text-sm font-bold text-slate-900">{active.example}</div>
              </div>
              <div className={`p-3.5 rounded-xl border ${palette.softBox}`}>
                <div className="text-[11px] font-mono font-bold uppercase opacity-75 mb-0.5">Key Flow</div>
                <div className="text-sm font-semibold">{active.flow}</div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 4: Q1 — WHAT IS MOSIP INJI? ("Q1 · Inji")
// ============================================================================
function Slide4() {
  const [activeIdx, setActiveIdx] = useState(1);

  const modules = [
    {
      role: '1. Issuer Module',
      name: 'Inji Certify',
      icon: Building2,
      short: 'Plugs into existing databases and signs W3C Verifiable Credentials.',
      bullets: [
        'Connects to existing hospital or university registries without rebuilding them.',
        'Pairs with eSignet for secure login and issues VCs over OpenID4VCI.',
        'Supports configurable credential templates and revocation lists.',
      ],
    },
    {
      role: '2. Holder Module',
      name: 'Inji Wallet',
      icon: Smartphone,
      short: 'Mobile app, Web portal, or printed QR code on paper (via PixelPass).',
      bullets: [
        'PixelPass compresses credentials into printable QR codes for non-smartphone users.',
        'Tuvali SDK enables offline phone-to-phone sharing over Bluetooth (BLE).',
        'Integrates Iriscan on-device Face Match so biometrics never leave the phone.',
      ],
    },
    {
      role: '3. Verifier Module',
      name: 'Inji Verify',
      icon: ShieldCheck,
      short: 'Scans QR codes or checks online presentations—even completely offline.',
      bullets: [
        'Verifies cryptographic signatures, expiry dates, and issuer trust in < 1 second.',
        'Works offline using cached issuer public keys at rural clinics or border desks.',
        'Accepts printed paper QR codes, mobile wallets, and OpenID4VP portals.',
      ],
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q1 · What is MOSIP Inji?"
        headline="MOSIP Inji is an open-source toolkit to issue, hold, and verify credentials — online or offline."
        subline="Click any module below to explore how Inji implements each side of the Trust Triangle."
        accent="emerald"
      />

      <div className="flex-1 flex flex-col justify-between gap-4">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 flex-1">
          {modules.map((m, idx) => {
            const Icon = m.icon;
            const isActive = activeIdx === idx;
            return (
              <motion.div
                key={m.name}
                {...cardSpring(idx * 0.07)}
                whileHover={{ y: -4 }}
                onClick={() => setActiveIdx(idx)}
                className={`rounded-2xl bg-white border p-5 flex flex-col justify-between cursor-pointer transition-all shadow-sm ${isActive
                  ? 'border-emerald-500 ring-2 ring-emerald-500/20 shadow-md'
                  : 'border-slate-200 hover:border-emerald-300'
                  }`}
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-xs font-mono font-bold uppercase px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                      {m.role}
                    </span>
                    <div className={`p-2.5 rounded-xl ${isActive ? 'bg-emerald-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                  </div>

                  <h3 className="text-xl font-extrabold text-slate-900 mb-2">{m.name}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed mb-4">{m.short}</p>

                  <AnimatePresence initial={false}>
                    {isActive && (
                      <motion.ul
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: 'auto' }}
                        exit={{ opacity: 0, height: 0 }}
                        className="space-y-2 pt-3 border-t border-emerald-100 overflow-hidden"
                      >
                        {m.bullets.map((b) => (
                          <li key={b} className="text-xs sm:text-sm text-slate-700 flex items-start gap-2 leading-snug">
                            <Check className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                            <span>{b}</span>
                          </li>
                        ))}
                      </motion.ul>
                    )}
                  </AnimatePresence>
                </div>

                {!isActive && (
                  <div className="pt-3 border-t border-slate-100 text-xs font-mono font-bold text-emerald-600 flex items-center gap-1">
                    Click to expand details <ChevronRight className="w-3.5 h-3.5" />
                  </div>
                )}
              </motion.div>
            );
          })}
        </div>

        {/* Bottom Public-Good Note */}
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Globe className="w-5 h-5 text-emerald-700 shrink-0" />
            <p className="text-xs sm:text-sm text-emerald-950">
              <strong>Open Public Good:</strong> Built by <strong>MOSIP (IIIT Bangalore)</strong>, now expanding beyond digital ID into healthcare, education, and agriculture.
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-emerald-800">
            <span className="px-2.5 py-1 rounded-lg bg-white border border-emerald-200 flex items-center gap-1">
              <ScanFace className="w-3.5 h-3.5" /> Iriscan Face Match
            </span>
            <span className="px-2.5 py-1 rounded-lg bg-white border border-emerald-200 flex items-center gap-1">
              <Bluetooth className="w-3.5 h-3.5" /> Tuvali BLE
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 5: Q1 — WHAT IS DIGILOCKER? ("Q1 · DigiLocker")
// ============================================================================
function Slide5() {
  const [activeLayer, setActiveLayer] = useState(2);
  const [activeUri, setActiveUri] = useState(0);

  const layers = [
    {
      name: '1. Citizen App & Web Portal',
      detail: 'Mobile & web interface with national Single Sign-On (MeriPehchaan).',
    },
    {
      name: '2. Consent & eSign Layer',
      detail: 'Captures explicit citizen consent before fetching or sharing official records.',
    },
    {
      name: '3. API Setu Partner Gateway',
      detail: 'Centralized national API gateway enforcing OAuth 2.0, PKI, and schema checks.',
    },
    {
      name: '4. Federated Issuer Repositories',
      detail: 'Source ministries, universities, and health systems remain the single source of truth.',
    },
  ];

  const uriExamples = [
    {
      label: 'Driving License',
      issuerId: 'in.gov.transport',
      docType: 'DRVLC',
      docId: 'DL0420269918',
      desc: 'Pulled directly from the Ministry of Road Transport repository on demand.',
    },
    {
      label: 'University Degree',
      issuerId: 'in.ac.nad.uni',
      docType: 'DGCER',
      docId: 'DEG202604182',
      desc: 'Fetched live from the National Academic Depository with student consent.',
    },
    {
      label: 'Health Record',
      issuerId: 'in.gov.abdm',
      docType: 'HLTHR',
      docId: 'ABHA91440219',
      desc: 'Linked to India’s ABHA health ID so patients can pull verified clinical summaries.',
    },
  ];

  const currentUri = uriExamples[activeUri];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q1 · What is DigiLocker?"
        headline="DigiLocker is India's national digital document locker connecting citizens directly to official issuers."
        subline="Instead of duplicating every database, DigiLocker pulls live records via a centralized API gateway."
        accent="violet"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 items-center">
        {/* Left: 4-Layer Architecture Stack */}
        <div className="lg:col-span-6 flex flex-col gap-2.5">
          <div className="text-xs font-mono font-bold uppercase tracking-wider text-violet-700 mb-1">
            4-Layer Architecture (Click any layer)
          </div>
          {layers.map((l, idx) => {
            const active = activeLayer === idx;
            return (
              <motion.div
                key={l.name}
                whileHover={{ x: 4 }}
                onClick={() => setActiveLayer(idx)}
                className={`rounded-2xl border p-4 cursor-pointer transition-all bg-white shadow-sm ${active
                  ? 'border-violet-600 ring-2 ring-violet-500/20 bg-violet-50/40'
                  : 'border-slate-200 hover:border-violet-300'
                  }`}
              >
                <div className="flex items-center justify-between">
                  <span className={`text-sm sm:text-base font-extrabold ${active ? 'text-violet-800' : 'text-slate-900'}`}>
                    {l.name}
                  </span>
                  <Layers className={`w-4 h-4 ${active ? 'text-violet-600' : 'text-slate-400'}`} />
                </div>
                <p className="text-xs sm:text-sm text-slate-600 mt-1 leading-snug">{l.detail}</p>
              </motion.div>
            );
          })}
        </div>

        {/* Right: Interactive Document URI Explorer */}
        <div className="lg:col-span-6 flex flex-col gap-4">
          <div className="rounded-2xl bg-white border border-violet-200 shadow-sm p-6">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-mono font-bold uppercase text-violet-700">
                Interactive Document URI Explorer
              </span>
              <span className="text-xs font-mono px-2.5 py-0.5 rounded-full bg-violet-50 text-violet-700 border border-violet-200">
                Zero DB Duplication
              </span>
            </div>

            <p className="text-sm text-slate-600 mb-4">
              DigiLocker stores a lightweight pointer formatted as{' '}
              <code className="font-mono font-bold text-violet-700">IssuerID - DocType - DocumentID</code>:
            </p>

            {/* 3 Example Buttons */}
            <div className="grid grid-cols-3 gap-2 mb-5">
              {uriExamples.map((ex, idx) => (
                <button
                  key={ex.label}
                  onClick={() => setActiveUri(idx)}
                  className={`py-2 px-2.5 rounded-xl text-xs font-bold border transition-all cursor-pointer ${activeUri === idx
                    ? 'bg-violet-600 text-white border-violet-600 shadow-sm'
                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:border-violet-300'
                    }`}
                >
                  {ex.label}
                </button>
              ))}
            </div>

            {/* Live URI Breakdown */}
            <motion.div
              key={activeUri}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-2xl bg-slate-50 border border-slate-200 p-4"
            >
              <div className="flex flex-wrap items-center gap-2 font-mono text-xs sm:text-sm font-extrabold mb-3">
                <span className="px-3 py-1.5 rounded-lg bg-blue-600 text-white">{currentUri.issuerId}</span>
                <span className="text-slate-400">-</span>
                <span className="px-3 py-1.5 rounded-lg bg-violet-600 text-white">{currentUri.docType}</span>
                <span className="text-slate-400">-</span>
                <span className="px-3 py-1.5 rounded-lg bg-orange-500 text-white">{currentUri.docId}</span>
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{currentUri.desc}</p>
            </motion.div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 6: Q2 — HOW INJI APPLIES VCs ("Q2 · VC Applications")
// ============================================================================
function Slide6() {
  const [minimalMode, setMinimalMode] = useState(true);
  const [tampered, setTampered] = useState(false);

  const capabilities = [
    { icon: ShieldCheck, label: 'W3C Standard VCs' },
    { icon: WifiOff, label: 'Works Offline (QR & BLE)' },
    { icon: QrCode, label: 'Paper QR Inclusive' },
    { icon: Lock, label: 'Zero Issuer Tracking' },
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q2 · VC Applications (MOSIP Inji)"
        headline="Inji puts the credential in the user's hands — supporting offline checks and privacy."
        subline="Test the two core VC superpowers below: sharing only what's needed and catching tampering instantly."
        accent="emerald"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 items-center">
        {/* Interactive Mini-Card Demo */}
        <div className="lg:col-span-7 rounded-2xl bg-white border border-slate-200 shadow-sm p-6 flex flex-col justify-between">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h3 className="text-lg font-extrabold text-slate-900">
                Interactive Privacy &amp; Tamper Check
              </h3>
              <motion.div
                key={tampered ? 'invalid' : 'valid'}
                initial={{ scale: 0.88, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className={`inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-mono font-extrabold text-white shadow-sm ${tampered ? 'bg-rose-600' : 'bg-emerald-600'
                  }`}
              >
                {tampered ? <ShieldAlert className="w-4 h-4" /> : <ShieldCheck className="w-4 h-4" />}
                {tampered ? 'INVALID (TAMPERED)' : 'VALID SIGNATURE'}
              </motion.div>
            </div>

            {/* Toggle Controls */}
            <div className="flex flex-wrap gap-2.5 mb-5">
              <button
                onClick={() => setMinimalMode((m) => !m)}
                className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold border flex items-center gap-2 cursor-pointer transition-all ${minimalMode
                  ? 'bg-emerald-600 text-white border-emerald-600 shadow-sm'
                  : 'bg-slate-50 text-slate-800 border-slate-200 hover:border-emerald-400'
                  }`}
              >
                {minimalMode ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                {minimalMode ? "Showing Only 'Fit: Yes'" : 'Showing Full Medical Card'}
              </button>

              <button
                onClick={() => setTampered((t) => !t)}
                className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold border flex items-center gap-2 cursor-pointer transition-all ${tampered
                  ? 'bg-slate-900 text-white border-slate-900'
                  : 'bg-orange-50 text-orange-700 border-orange-300 hover:bg-orange-500 hover:text-white'
                  }`}
              >
                {tampered ? <RotateCcw className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
                {tampered ? 'Reset Original VC' : 'Simulate Edit / Tamper'}
              </button>
            </div>

            {/* Credential Preview Box */}
            <div
              className={`rounded-2xl border-2 p-4 transition-colors ${tampered ? 'bg-rose-50/70 border-rose-400' : 'bg-emerald-50/50 border-emerald-200'
                }`}
            >
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-sm">
                <div className="p-3 rounded-xl bg-white border border-slate-200 flex justify-between">
                  <span className="text-slate-500">Holder</span>
                  <span className="font-bold text-slate-900">Sita Thapa</span>
                </div>
                <div className={`p-3 rounded-xl border flex justify-between ${tampered ? 'bg-rose-100 border-rose-400' : 'bg-white border-slate-200'}`}>
                  <span className="text-slate-500">Status</span>
                  <span className={`font-mono font-extrabold ${tampered ? 'text-rose-700' : 'text-emerald-700'}`}>
                    {tampered ? 'FIT (Edited!)' : 'FIT: YES'}
                  </span>
                </div>

                {!minimalMode && (
                  <>
                    <div className="p-3 rounded-xl bg-white border border-slate-200 flex justify-between">
                      <span className="text-slate-500">Blood Group</span>
                      <span className="font-bold text-slate-900">O+</span>
                    </div>
                    <div className="p-3 rounded-xl bg-white border border-slate-200 flex justify-between">
                      <span className="text-slate-500">Allergies &amp; Labs</span>
                      <span className="font-bold text-slate-900">Penicillin · Hb 13.8</span>
                    </div>
                  </>
                )}
              </div>

              {minimalMode && (
                <div className="mt-3 text-xs font-mono text-emerald-800 flex items-center gap-1.5">
                  <Lock className="w-3.5 h-3.5" />
                  Selective Disclosure active: Blood group, allergies, and lab values stay hidden on the user’s phone.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right: 4 Capability Pills */}
        <div className="lg:col-span-5 flex flex-col gap-3">
          <div className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500 mb-1">
            Core Inji VC Capabilities
          </div>
          {capabilities.map((cap, idx) => {
            const Icon = cap.icon;
            return (
              <motion.div
                key={cap.label}
                {...cardSpring(idx * 0.06)}
                className="rounded-2xl bg-white border border-emerald-200 shadow-sm p-4 flex items-center gap-4"
              >
                <div className="p-2.5 rounded-xl bg-emerald-600 text-white shrink-0 shadow-sm">
                  <Icon className="w-5 h-5" />
                </div>
                <span className="text-base font-extrabold text-slate-900">{cap.label}</span>
              </motion.div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 7: Q2 — INJI VS DIGILOCKER SIDE-BY-SIDE ("Q2 · VC Applications")
// ============================================================================
function Slide7() {
  const [highlightRow, setHighlightRow] = useState(2);

  const rows = [
    {
      dim: 'Trust Model',
      inji: 'Decentralized signatures + Public Keys',
      digi: 'Central API Setu gateway + Federated Issuer APIs',
    },
    {
      dim: 'Where Docs Live',
      inji: "User's phone wallet or printed QR",
      digi: 'Cloud locker pointing to issuer URIs',
    },
    {
      dim: 'Offline Verification',
      inji: 'Yes — QR & Bluetooth (BLE)',
      digi: 'No — requires live internet',
    },
    {
      dim: 'Privacy / Tracking',
      inji: 'No phone-home during verification',
      digi: 'Gateway logs consent & access',
    },
    {
      dim: 'Cross-Border Use',
      inji: 'Native via open W3C standards',
      digi: 'Primarily domestic national gateway',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q2 · VC Applications & Comparison"
        headline="Inji is decentralized and offline-first; DigiLocker is gateway-based and cloud-first."
        subline="Click any row to compare how each architecture handles trust, connectivity, and cross-border use."
        accent="violet"
      />

      <div className="flex-1 flex flex-col justify-between gap-4">
        <div className="rounded-2xl bg-white border border-slate-200 shadow-sm overflow-hidden flex-1 flex flex-col">
          <div className="grid grid-cols-12 px-5 py-3.5 bg-slate-50 border-b border-slate-200 text-xs font-mono font-extrabold uppercase tracking-wider">
            <div className="col-span-3 text-slate-500">Dimension</div>
            <div className="col-span-5 text-emerald-700">MOSIP Inji (Open VC Stack)</div>
            <div className="col-span-4 text-violet-700">DigiLocker (National Locker)</div>
          </div>

          <div className="divide-y divide-slate-100 flex-1 flex flex-col justify-around">
            {rows.map((r, idx) => {
              const active = highlightRow === idx;
              return (
                <div
                  key={r.dim}
                  onClick={() => setHighlightRow(idx)}
                  className={`grid grid-cols-12 px-5 py-3.5 text-sm items-center cursor-pointer transition-colors ${active ? 'bg-emerald-50/70' : 'hover:bg-slate-50'
                    }`}
                >
                  <div className="col-span-3 font-extrabold text-slate-900">{r.dim}</div>
                  <div className={`col-span-5 pr-4 ${active ? 'text-emerald-900 font-bold' : 'text-slate-700'}`}>
                    {r.inji}
                  </div>
                  <div className="col-span-4 text-slate-600">{r.digi}</div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="rounded-2xl bg-gradient-to-r from-emerald-50 via-white to-violet-50 border border-slate-200 px-5 py-3.5 shadow-sm">
          <p className="text-sm font-semibold text-slate-800 text-center">
            <strong className="text-emerald-700">Takeaway:</strong> Both eliminate paper forgery — DigiLocker is a strong model for national document access, while Inji is ideal for portable, offline, and cross-border VCs.
          </p>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 8: Q3 — WHAT WORK CAN BE DONE IN THE HEALTH SECTOR? ("Q3 · Health Work")
// ============================================================================
function Slide8() {
  const [selected, setSelected] = useState(0);

  const workflows = [
    {
      title: 'Verifiable Health Insurance Cards',
      icon: CreditCard,
      tag: 'HIB · Offline Eligibility',
      color: 'border-emerald-300',
      iconBg: 'bg-emerald-600 text-white',
      desc: 'HIB recently allowed digital cards and photocopies (Nov 2026); VCs make them tamper-proof and checkable offline at rural health posts.',
      impact: 'Stops fake photocopies and speeds up patient intake where internet is unreliable.',
    },
    {
      title: 'Maternal & Emergency Referral VCs',
      icon: HeartPulse,
      tag: 'Safe Motherhood',
      color: 'border-rose-300',
      iconBg: 'bg-rose-600 text-white',
      desc: 'Rural health posts sign antenatal triage and risk flags into offline-verifiable VCs for mothers traveling to Kathmandu.',
      impact: 'Enables zero-delay emergency admission at tertiary hospitals without repeating critical lab tests.',
    },
    {
      title: 'Portable Patient Summaries & Referrals',
      icon: HeartPulse,
      tag: 'Continuity of Care',
      color: 'border-blue-300',
      iconBg: 'bg-blue-600 text-white',
      desc: 'Patients carry verified blood group, allergies, and prescriptions between primary clinics and referral hospitals.',
      impact: 'Eliminates lost paper booklets and reduces repeat diagnostic tests.',
    },
    {
      title: 'Verifiable Health Worker Licenses',
      icon: Award,
      tag: 'Clinical Governance',
      color: 'border-violet-300',
      iconBg: 'bg-violet-600 text-white',
      desc: 'Revocable digital credentials for doctors, nurses, and accredited clinics.',
      impact: 'Hospitals and patients can confirm active medical registration in seconds.',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q3 · Health Sector Opportunities"
        headline="Four practical health workflows in Nepal where Verifiable Credentials solve real friction."
        subline="Click any card to highlight its practical impact."
        accent="coral"
      />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 flex-1">
        {workflows.map((w, idx) => {
          const Icon = w.icon;
          const active = selected === idx;
          return (
            <motion.div
              key={w.title}
              {...cardSpring(idx * 0.06)}
              whileHover={{ y: -4 }}
              onClick={() => setSelected(idx)}
              className={`rounded-2xl bg-white border p-5 flex flex-col justify-between cursor-pointer transition-all shadow-sm ${active ? 'border-orange-500 ring-2 ring-orange-500/20 shadow-md' : `${w.color} hover:border-slate-300`
                }`}
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className={`p-2.5 rounded-xl shadow-sm ${w.iconBg}`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <span className="text-xs font-mono font-bold px-3 py-1 rounded-full bg-slate-100 text-slate-700">
                    {w.tag}
                  </span>
                </div>
                <h3 className="text-lg font-extrabold text-slate-900 mb-2">{w.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{w.desc}</p>
              </div>

              <div
                className={`mt-4 pt-3 border-t text-xs font-semibold flex items-center gap-2 ${active ? 'border-orange-100 text-orange-700' : 'border-slate-100 text-slate-500'
                  }`}
              >
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{w.impact}</span>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 9: Q4 — WHAT RESEARCH CAN KU BE INVOLVED IN? ("Q4 · KU Research")
// ============================================================================
function Slide9() {
  const tracks = [
    {
      num: '01',
      title: 'Clinical Data in VCs',
      icon: Database,
      question: 'How to package standard health summaries (HL7 FHIR) into compact W3C VCs and QR codes.',
    },
    {
      num: '02',
      title: 'Offline Verification & Revocation',
      icon: WifiOff,
      question: 'How to reliably verify and sync revoked clinic or patient credentials in low-connectivity rural areas.',
    },
    {
      num: '03',
      title: 'Privacy & Selective Disclosure',
      icon: Lock,
      question: 'Sharing minimum clinical data (e.g., Fit/Unfit vs. full chart) using SD-JWT.',
    },
    {
      num: '04',
      title: 'Inclusive Usability',
      icon: Users,
      question: 'Designing mobile wallet + printed paper-QR flows for elderly and low-literacy patients.',
    },
    {
      num: '05',
      title: 'Fraud Prevention & Holder Binding',
      icon: ScanFace,
      question: 'Combining on-device biometrics (e.g., Iriscan face match) and trust registries to stop fake issuance.',
    },
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q4 · KU Research Directions"
        headline="KU can bridge computer science and clinical healthcare across five focused research tracks."
        subline="Combining engineering rigor with real-world usability and clinical validation."
        accent="indigo"
      />

      <div className="grid grid-cols-1 md:grid-cols-6 gap-4 flex-1 content-center">
        {tracks.map((t, idx) => {
          const Icon = t.icon;
          const colSpan = idx < 3 ? 'md:col-span-2' : 'md:col-span-3';
          return (
            <motion.div
              key={t.num}
              {...cardSpring(idx * 0.06)}
              whileHover={{ y: -4 }}
              className={`${colSpan} rounded-2xl bg-white border border-indigo-200 hover:border-indigo-400 shadow-sm p-5 flex flex-col justify-between transition-all`}
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-mono font-extrabold px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200">
                    TRACK {t.num}
                  </span>
                  <div className="p-2 rounded-xl bg-indigo-600 text-white shadow-sm">
                    <Icon className="w-4 h-4" />
                  </div>
                </div>
                <h3 className="text-lg font-extrabold text-slate-900 mb-2">{t.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{t.question}</p>
              </div>
            </motion.div>
          );
        })}
      </div>

      <div className="mt-4 rounded-xl bg-indigo-50 border border-indigo-200 px-5 py-3 flex items-center gap-3">
        <Microscope className="w-5 h-5 text-indigo-700 shrink-0" />
        <p className="text-xs sm:text-sm text-indigo-950 font-medium">
          <strong>Research Fit:</strong> Each track maps naturally to graduate theses, open-source pilots, and publishable health-informatics evaluations.
        </p>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 10: Q5 — FLAGSHIP HEALTH USE CASE: THE PROBLEM ("Q5 · Health Use Case")
// ============================================================================
function Slide10() {
  const paperPoints = [
    'Unverifiable paper reports that anyone can copy or alter.',
    'Clinic fraud creates distrust among foreign employers and embassies.',
    'Patients lose paper referral files between health posts and hospitals.',
    'Sharing a paper report overshares private medical history unnecessarily.',
  ];

  const vcPoints = [
    'Cryptographically signed by an accredited clinic at the point of care.',
    'Verified offline in under 1 second with zero phone calls to the clinic.',
    'Revoking a fraudulent clinic’s key immediately invalidates its certificates.',
    'Patient shares only the exact fields each verifier is authorized to see.',
  ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q5 · Flagship Health Use Case"
        headline="Use Case: Portable Medical Fitness & Clinical Referral Credential."
        subline="Comparing today’s fragile paper workflow with a cryptographically verifiable credential."
        accent="coral"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 flex-1 items-stretch">
        {/* Left: Today's Paper Reality */}
        <motion.div
          {...cardSpring(0.05)}
          className="rounded-2xl bg-white border-2 border-orange-300 shadow-sm p-6 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-5">
              <span className="px-3 py-1 rounded-full bg-orange-50 text-orange-700 border border-orange-200 text-xs font-mono font-extrabold uppercase">
                Today's Paper Reality
              </span>
              <div className="p-2.5 rounded-xl bg-orange-500 text-white">
                <XCircle className="w-5 h-5" />
              </div>
            </div>

            <ul className="space-y-4">
              {paperPoints.map((pt) => (
                <li key={pt} className="flex items-start gap-3 text-base text-slate-700 leading-snug">
                  <AlertTriangle className="w-5 h-5 text-orange-500 shrink-0 mt-0.5" />
                  <span>{pt}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-6 pt-3 border-t border-orange-100 text-xs font-mono font-bold text-orange-700">
            Result: High fraud risk, slow manual checks, and low privacy.
          </div>
        </motion.div>

        {/* Right: With Verifiable Credentials */}
        <motion.div
          {...cardSpring(0.12)}
          className="rounded-2xl bg-white border-2 border-emerald-400 shadow-md shadow-emerald-500/10 p-6 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between mb-5">
              <span className="px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-mono font-extrabold uppercase">
                With Verifiable Credentials
              </span>
              <div className="p-2.5 rounded-xl bg-emerald-600 text-white">
                <CheckCircle2 className="w-5 h-5" />
              </div>
            </div>

            <ul className="space-y-4">
              {vcPoints.map((pt) => (
                <li key={pt} className="flex items-start gap-3 text-base text-slate-800 font-medium leading-snug">
                  <ShieldCheck className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                  <span>{pt}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-6 pt-3 border-t border-emerald-100 text-xs font-mono font-bold text-emerald-700">
            Result: Instant offline trust, revocable clinics, and patient-controlled privacy.
          </div>
        </motion.div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 11: Q5 — STEP-BY-STEP PIPELINE ARCHITECTURE ("Q5 · Health Use Case")
// ============================================================================
function Slide11() {
  const [step, setStep] = useState(3);
  const [view, setView] = useState('employer');
  const isEmployer = view === 'employer';

  const steps = [
    { num: 0, label: '1. Issue', desc: 'Accredited Clinic runs the check-up and signs the W3C Health VC via Inji Certify.' },
    { num: 1, label: '2. Hold', desc: 'Patient stores the VC in Inji Wallet (or printed QR card) with optional on-device face match.' },
    { num: 2, label: '3. Present', desc: 'Patient shares only the required fields via QR, Bluetooth (BLE), or online presentation.' },
    { num: 3, label: '4. Verify', desc: 'Verifier checks the clinic signature and revocation list against the Health Trust Registry.' },
  ];

  const fields = isEmployer
    ? [
      { k: 'Name', v: 'Sita Thapa' },
      { k: 'Clinic Accredited', v: 'Yes (Verified)' },
      { k: 'Fitness Status', v: 'FIT' },
    ]
    : [
      { k: 'Name', v: 'Sita Thapa' },
      { k: 'Blood Group', v: 'O Positive (O+)' },
      { k: 'Allergies', v: 'Penicillin' },
      { k: 'Active Medications', v: 'None' },
      { k: 'Last Check-up', v: '2026-11-12' },
    ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Q5 · Step-by-Step Pipeline"
        headline="One clinical issuance can safely serve both an employer and a referral hospital."
        accent="coral"
      />

      <div className="flex-1 flex flex-col justify-between gap-3.5">
        {/* Interactive Step-Through SVG Pipeline */}
        <div className="rounded-2xl bg-white border border-slate-200 shadow-sm px-4 py-3">
          <svg viewBox="0 0 920 112" className="w-full h-24">
            {/* Connectors */}
            <line x1="200" y1="54" x2="270" y2="54" stroke={step >= 0 ? '#059669' : '#CBD5E1'} strokeWidth="2.5" strokeDasharray="5 4" />
            <polygon points="268,49 278,54 268,59" fill={step >= 0 ? '#059669' : '#CBD5E1'} />

            <line x1="478" y1="54" x2="548" y2="54" stroke={step >= 2 ? '#EA580C' : '#CBD5E1'} strokeWidth="2.5" strokeDasharray="5 4" />
            <polygon points="546,49 556,54 546,59" fill={step >= 2 ? '#EA580C' : '#CBD5E1'} />

            <line x1="726" y1="54" x2="764" y2="54" stroke={step === 3 ? '#7C3AED' : '#CBD5E1'} strokeWidth="2.5" strokeDasharray="4 4" />

            {/* Node 1: Clinic */}
            <g onClick={() => setStep(0)} className="cursor-pointer">
              <rect x="12" y="16" width="188" height="76" rx="14" fill={step === 0 ? '#EFF6FF' : '#FFFFFF'} stroke={step === 0 ? '#2563EB' : '#CBD5E1'} strokeWidth={step === 0 ? 3 : 1.75} />
              <text x="106" y="47" textAnchor="middle" fill="#0F172A" fontSize="13" fontWeight="800">1. Accredited Clinic</text>
              <text x="106" y="68" textAnchor="middle" fill="#2563EB" fontSize="11" fontFamily="monospace" fontWeight="700">Inji Certify</text>
            </g>

            {/* Node 2: Patient */}
            <g onClick={() => setStep(1)} className="cursor-pointer">
              <rect x="278" y="16" width="200" height="76" rx="14" fill={step === 1 || step === 2 ? '#ECFDF5' : '#FFFFFF'} stroke={step === 1 || step === 2 ? '#059669' : '#CBD5E1'} strokeWidth={step === 1 || step === 2 ? 3 : 1.75} />
              <text x="378" y="45" textAnchor="middle" fill="#0F172A" fontSize="13" fontWeight="800">2. Patient Wallet</text>
              <text x="378" y="64" textAnchor="middle" fill="#059669" fontSize="10.5" fontFamily="monospace" fontWeight="700">Inji / Printed QR</text>
              <text x="378" y="79" textAnchor="middle" fill="#64748B" fontSize="9.5">+ Optional Face Match</text>
            </g>

            {/* Node 3: Verifier */}
            <g onClick={() => setStep(3)} className="cursor-pointer">
              <rect x="556" y="16" width="170" height="76" rx="14" fill={step === 3 ? '#FFF7ED' : '#FFFFFF'} stroke={step === 3 ? '#EA580C' : '#CBD5E1'} strokeWidth={step === 3 ? 3 : 1.75} />
              <text x="641" y="47" textAnchor="middle" fill="#0F172A" fontSize="13" fontWeight="800">3. Verifier Desk</text>
              <text x="641" y="68" textAnchor="middle" fill="#EA580C" fontSize="11" fontFamily="monospace" fontWeight="700">Inji Verify</text>
            </g>

            {/* Node 4: Trust Registry */}
            <g onClick={() => setStep(3)} className="cursor-pointer">
              <rect x="764" y="16" width="144" height="76" rx="14" fill={step === 3 ? '#F5F3FF' : '#FFFFFF'} stroke={step === 3 ? '#7C3AED' : '#CBD5E1'} strokeWidth={step === 3 ? 3 : 1.75} />
              <text x="836" y="46" textAnchor="middle" fill="#0F172A" fontSize="12" fontWeight="800">Trust Registry</text>
              <text x="836" y="66" textAnchor="middle" fill="#7C3AED" fontSize="10" fontFamily="monospace" fontWeight="700">Clinics &amp; Revoked</text>
            </g>
          </svg>

          {/* 4 Step Buttons + Active Explanation */}
          <div className="flex flex-wrap items-center justify-between gap-2 pt-2.5 border-t border-slate-100">
            <div className="flex flex-wrap gap-1.5">
              {steps.map((s) => (
                <button
                  key={s.num}
                  onClick={() => setStep(s.num)}
                  className={`px-3 py-1 rounded-lg text-xs font-bold border cursor-pointer transition-all ${step === s.num
                    ? 'bg-orange-600 text-white border-orange-600'
                    : 'bg-slate-50 text-slate-600 border-slate-200 hover:border-orange-300'
                    }`}
                >
                  {s.label}
                </button>
              ))}
            </div>
            <p className="text-xs sm:text-sm font-medium text-slate-700">{steps[step].desc}</p>
          </div>
        </div>

        {/* Interactive Verifier View Switcher */}
        <div className="rounded-2xl bg-white border border-slate-200 shadow-sm p-5 flex-1 flex flex-col justify-between">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
              Interactive Verifier View Switcher
            </span>
            <div className="inline-flex p-1 rounded-xl bg-slate-100 border border-slate-200">
              <button
                onClick={() => setView('employer')}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold cursor-pointer transition-all ${isEmployer ? 'bg-orange-600 text-white shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
              >
                Employer / Embassy View
              </button>
              <button
                onClick={() => setView('hospital')}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold cursor-pointer transition-all ${!isEmployer ? 'bg-emerald-600 text-white shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
              >
                Emergency / Referral Hospital View
              </button>
            </div>
          </div>

          <motion.div
            key={view}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-5 gap-2.5"
          >
            {fields.map((f) => (
              <div
                key={f.k}
                className={`p-3 rounded-xl border ${isEmployer ? 'bg-orange-50/70 border-orange-200' : 'bg-emerald-50/70 border-emerald-200'
                  }`}
              >
                <div className="text-[11px] font-mono font-semibold text-slate-500">{f.k}</div>
                <div className="text-sm font-extrabold text-slate-900 mt-0.5">{f.v}</div>
              </div>
            ))}
          </motion.div>

          <div className="mt-3 text-xs text-slate-600 flex items-center gap-2">
            <Lock className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
            {isEmployer
              ? 'Medical history, blood group, allergies, and lab details remain completely hidden from the employer.'
              : 'Clinical staff receive verified emergency and referral details directly from the patient’s credential.'}
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 12: QUICK FEASIBILITY CHECK ("Feasibility")
// ============================================================================
function Slide12() {
  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Feasibility · 1-Day Local Test"
        headline="A quick 1-day local test confirms MOSIP Inji runs cleanly out of the box."
        subline="Just a small local sanity check with synthetic data before committing to a full pilot."
        accent="emerald"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 flex-1 items-stretch">
        {/* Card 1: What Was Tested */}
        <motion.div
          {...cardSpring(0.06)}
          className="rounded-2xl bg-white border border-emerald-200 shadow-sm p-6 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2.5 rounded-xl bg-emerald-600 text-white shadow-sm">
                <Terminal className="w-5 h-5" />
              </div>
              <h3 className="text-xl font-extrabold text-slate-900">What Was Tested</h3>
            </div>

            <ul className="space-y-3.5 text-sm sm:text-base text-slate-700 leading-relaxed">
              <li className="flex items-start gap-2.5">
                <Check className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                <span>Configured <strong>MOSIP Inji</strong> locally using synthetic data only—with zero changes to Inji’s core code.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                <span>Issued three sample credentials: <strong>Student ID</strong>, <strong>Health Card</strong>, and <strong>Fitness Certificate</strong>.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
                <span>QR code verification and credential revocation worked end to end across sample desks and Inji Web.</span>
              </li>
            </ul>
          </div>

          <div className="mt-6 pt-3 border-t border-slate-100 text-xs font-mono text-slate-400">
            Localhost sandbox · Synthetic records only · Zero running cost
          </div>
        </motion.div>

        {/* Card 2: Next Engineering Steps */}
        <motion.div
          {...cardSpring(0.12)}
          className="rounded-2xl bg-white border border-blue-200 shadow-sm p-6 flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2.5 rounded-xl bg-blue-600 text-white shadow-sm">
                <ArrowRight className="w-5 h-5" />
              </div>
              <h3 className="text-xl font-extrabold text-slate-900">Next Engineering Steps</h3>
            </div>

            <ul className="space-y-3.5 text-sm sm:text-base text-slate-700 leading-relaxed">
              <li className="flex items-start gap-2.5">
                <Key className="w-5 h-5 text-blue-600 shrink-0 mt-0.5" />
                <span>Replace the placeholder login page with production <strong>eSignet</strong> authentication.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <Smartphone className="w-5 h-5 text-blue-600 shrink-0 mt-0.5" />
                <span>Move from a browser test wallet to <strong>Inji Mobile</strong> with hardware keystore protection.</span>
              </li>
              <li className="flex items-start gap-2.5">
                <Lock className="w-5 h-5 text-blue-600 shrink-0 mt-0.5" />
                <span>Add true <strong>SD-JWT selective disclosure</strong> and full <strong>offline public-key caching</strong>.</span>
              </li>
            </ul>
          </div>

          <div className="mt-6 pt-3 border-t border-slate-100 text-xs font-mono text-slate-500">
            Confirms technical feasibility — ready for structured research &amp; clinical design.
          </div>
        </motion.div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE 13: SUMMARY & DISCUSSION ("Summary")
// ============================================================================
function Slide13({ goToSlide }) {
  const [role, setRole] = useState('triage');
  const isTriage = role === 'triage';

  const pipeline = [
    {
      step: '01 · Issue',
      actor: 'Rural Health Post + Inji Certify',
      detail: 'Rural midwife/FCHV conducts ANC exam and detects high-risk pre-eclampsia; Inji Certify signs offline W3C Maternal Referral VC (Ed25519) with MoHP trust anchor.',
      accent: 'emerald',
    },
    {
      step: '02 · Hold',
      actor: 'Matri Surakshya Card + Inji Wallet',
      detail: 'Mother & escort hold VC in Inji Wallet or printed PixelPass 2D QR on the maternal booklet—operates 100% offline across remote mountain ambulances.',
      accent: 'blue',
    },
    {
      step: '03 · Present',
      actor: 'Selective Disclosure (SD-JWT VP)',
      detail: 'Presents emergency triage indicators & blood group to the labor ward, while cryptographically blinding sensitive social/stigmatizing attributes from desk clerks.',
      accent: 'indigo',
    },
    {
      step: '04 · Verify',
      actor: 'Inji Verify at Tertiary Center',
      detail: 'Prasuti Griha / TUTH emergency desk scans QR with zero phone call to rural clinic, verifying did:web signature in milliseconds for immediate OT admission.',
      accent: 'coral',
    },
  ];

  const disclosed = isTriage
    ? [
        { k: 'Patient Name', v: 'Sita Maya Tamang (24y)' },
        { k: 'Gestational Age', v: '34 Weeks + 4 Days (Pre-Term Risk)' },
        { k: 'Primary Referral Diagnosis', v: 'Severe Pre-Eclampsia (BP 160/110 mmHg)' },
        { k: 'Blood Group & Rh', v: 'O Negative (Rh -ve) · Alert!' },
        { k: 'Pre-Referral Medication', v: 'MgSO4 10g IM + Nifedipine given @ 06:30' },
        { k: 'Origin Birthing Center', v: 'Jumla Rural Health Post (did:web Validated ✓)' },
      ]
    : [
        { k: 'Patient Name', v: 'Sita Maya Tamang' },
        { k: 'Referral Urgency', v: 'CRITICAL MATERNAL REFERRAL (APPROVED)' },
        { k: 'Aama Surakshya Scheme', v: 'Gov Safe Motherhood Enrolled ✓' },
        { k: 'Transport Grant', v: 'Mountain Referral Subsidy (NPR 4,000)' },
        { k: 'Clinical Labs & Vitals', v: '[BLINDED - Medical Confidentiality]' },
        { k: 'Sensitive Social / HIV Data', v: '[BLINDED - Anti-Stigma Protection]' },
      ];

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Closing Case · MOSIP Inji for Health Equity"
        headline="Maternal Emergency Referral VC: Rural Health Post to Kathmandu"
        subline="Ensuring zero-delay triage and anti-stigma privacy for marginalized pregnant women referred from remote mountain clinics to urban tertiary hospitals."
        accent="coral"
      />

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 items-stretch">
        {/* Left: 4-Stage Rural Maternal Referral Pipeline */}
        <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-3">
          {pipeline.map((item) => {
            const p = ACCENTS[item.accent] || ACCENTS.emerald;
            return (
              <div
                key={item.step}
                className="rounded-2xl bg-white border border-slate-200 p-4 shadow-sm flex flex-col justify-between gap-2"
              >
                <div>
                  <div className="flex items-center justify-between mb-1.5">
                    <span className={`text-[10px] font-mono font-bold uppercase px-2.5 py-0.5 rounded-full border ${p.pill}`}>
                      {item.step}
                    </span>
                  </div>
                  <div className="text-sm font-extrabold text-slate-900 mb-1">{item.actor}</div>
                  <p className="text-xs text-slate-600 leading-relaxed">{item.detail}</p>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right: Interactive Selective Disclosure Preview */}
        <div className="lg:col-span-5 rounded-2xl bg-white border border-slate-200 p-4 shadow-sm flex flex-col justify-between gap-3">
          <div>
            <div className="flex items-center justify-between gap-2 mb-3">
              <span className="text-xs font-mono font-bold uppercase text-rose-700 bg-rose-50 border border-rose-200 px-2.5 py-1 rounded-full">
                Selective VP View
              </span>
              <div className="inline-flex rounded-xl bg-slate-100 p-1 gap-1">
                <button
                  onClick={() => setRole('triage')}
                  className={`px-2.5 py-1 rounded-lg text-xs font-bold cursor-pointer transition-all ${
                    isTriage ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  Labor Ward / OT
                </button>
                <button
                  onClick={() => setRole('clerk')}
                  className={`px-2.5 py-1 rounded-lg text-xs font-bold cursor-pointer transition-all ${
                    !isTriage ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  Admission Desk
                </button>
              </div>
            </div>

            <div className="space-y-2">
              {disclosed.map((row) => (
                <div
                  key={row.k}
                  className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-slate-50 border border-slate-200"
                >
                  <span className="text-xs font-semibold text-slate-500">{row.k}</span>
                  <span className="text-xs font-mono font-bold text-slate-900 text-right">{row.v}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 text-[11px] font-mono text-slate-500">
            <span>{isTriage ? 'Immediate Rh- blood prep & emergency OT alert' : 'Sensitive social/caste data blinded'}</span>
            <button
              onClick={() => goToSlide(6)}
              className="text-rose-700 font-bold hover:underline cursor-pointer"
            >
              View Inji Arch →
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ============================================================================
// SLIDE REGISTRY (15 SLIDES)
// ============================================================================
function SlideLifecycle() {
  return (
    <div className="h-full flex flex-col justify-center">
      <SlideHeader
        badge="Foundations · Interactive"
        headline="Verifiable Credential Lifecycle & Selective VP"
        subline="Step through Registry, Issuance, Request, Selective Disclosure, and Dual-Check Verification."
        accent="blue"
      />
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <iframe
          srcDoc={lifecycleHtml}
          title="Verifiable Credential Lifecycle Architecture"
          style={{ width: '100%', height: 'min(560px, calc(100vh - 215px))', border: 0, display: 'block' }}
        />
      </div>
    </div>
  );
}

function SlideVCtoVP() {
  return (
    <div className="h-full flex flex-col justify-center">
      <SlideHeader
        badge="Foundations · Interactive"
        headline="Multi-VC Bundling & Selective Presentation"
        subline="Combine claims from multiple VCs into one Verifiable Presentation with holder binding."
        accent="blue"
      />
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <iframe
          srcDoc={vcToVpHtml}
          title="Verifiable Credentials to Presentation Flow"
          style={{ width: '100%', height: 'min(560px, calc(100vh - 215px))', border: 0, display: 'block' }}
        />
      </div>
    </div>
  );
}

function SlideTwoDids() {
  return (
    <div className="h-full flex flex-col justify-center">
      <SlideHeader
        badge="Foundations · Interactive"
        headline="How Two DIDs Work: Issue, Present, Verify"
        subline="Toggle between Real Holder and Thief to see how dual-DID holder binding stops stolen credentials."
        accent="blue"
      />
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <iframe
          srcDoc={twoDidsHtml}
          title="How Two DIDs Work: Issue, Present, Verify"
          style={{ width: '100%', height: 'min(560px, calc(100vh - 215px))', border: 0, display: 'block' }}
        />
      </div>
    </div>
  );
}

function SlideInjiArch() {
  return (
    <div className="h-full flex flex-col justify-center">
      <SlideHeader
        badge="Q1 · Inji · Interactive"
        headline="MOSIP Inji System Architecture"
        subline="Explore OpenID4VCI issuance, OpenID4VP online verification, and PixelPass / BLE offline verification."
        accent="emerald"
      />
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <iframe
          srcDoc={injiArchHtml}
          title="MOSIP Inji Architecture Diagram"
          style={{ width: '100%', height: 'min(560px, calc(100vh - 215px))', border: 0, display: 'block' }}
        />
      </div>
    </div>
  );
}

function SlideAdaptation() {
  const [activeLayer, setActiveLayer] = useState(0);

  const layers = [
    {
      id: 0,
      tag: '01 · Data & Records',
      title: 'Existing DB / EHR / SIS',
      unchanged: 'PostgreSQL, MySQL, Bahmni / OpenMRS, or University SIS keeps owning records and workflows.',
      adapter: 'Add a read-only SQL view or REST DataProviderPlugin in Inji Certify that maps rows into VC claims.',
      bridge: 'SQL View / Plugin → JSON-LD VC Template',
      example: 'In our KU-VC stack, Certify queries student_records in PostgreSQL via scope SQL—zero EHR/SIS rewrite.',
      accent: 'blue',
    },
    {
      id: 1,
      tag: '02 · Identity & Auth',
      title: 'Existing Login / SSO / OTP',
      unchanged: 'Campus SSO, hospital staff/patient login, or national ID portal stays the primary authentication UI.',
      adapter: 'Expose standard OIDC / OAuth 2.0 tokens (or plug into eSignet) with credential-specific scopes.',
      bridge: 'Existing IdP → Scoped OAuth 2.0 Access Token',
      example: 'auth-service issues RS256 OIDC tokens + JWKS directly to Mimoto/Wallet without migrating passwords.',
      accent: 'indigo',
    },
    {
      id: 2,
      tag: '03 · Signing & Trust',
      title: 'Drop-in Issuer & Registry',
      unchanged: 'Legacy portals do not need custom cryptography, DID resolution, or W3C proof-suite logic.',
      adapter: 'Deploy Inji Certify alongside existing apps; publish Ed25519/RSA public keys at /.well-known/did.json.',
      bridge: 'Inji Certify + did:web + StatusList2021',
      example: 'Existing admin portals trigger issuance/revocation via REST while Certify handles signing & StatusList2021.',
      accent: 'emerald',
    },
    {
      id: 3,
      tag: '04 · Verifier & Offline',
      title: 'Progressive Rollout Channels',
      unchanged: 'Paper workflows, counter desks, and employer/pharmacy portals continue working during transition.',
      adapter: 'Embed Inji Verify QR/REST checks in verifier desks; issue PixelPass QR PDFs alongside Inji Wallet.',
      bridge: 'Inji Wallet / Printed QR ↔ Inji Verify (Online or BLE)',
      example: 'Clinics without constant internet still verify signed PixelPass QRs offline using cached did:web keys.',
      accent: 'coral',
    },
  ];

  const current = layers[activeLayer];
  const palette = ACCENTS[current.accent] || ACCENTS.blue;

  return (
    <div className="h-full flex flex-col">
      <SlideHeader
        badge="Adaptation · Brownfield Integration"
        headline="How existing systems adapt without a rip-and-replace."
        subline="Keep existing databases, EHRs, and login portals intact—wrap them with 4 thin, standards-based seams."
        accent="emerald"
      />

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-4 items-stretch">
        {/* Left: 4 Clickable Integration Seams */}
        <div className="lg:col-span-5 flex flex-col justify-between gap-2.5">
          {layers.map((layer, idx) => {
            const isSelected = idx === activeLayer;
            const p = ACCENTS[layer.accent] || ACCENTS.blue;
            return (
              <button
                key={layer.id}
                onClick={() => setActiveLayer(idx)}
                className={`text-left p-3.5 rounded-2xl border transition-all cursor-pointer bg-white ${
                  isSelected ? `${p.ring} shadow-md` : 'border-slate-200 hover:border-slate-300 shadow-sm'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className={`text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-full border ${p.pill}`}>
                    {layer.tag}
                  </span>
                  <ArrowRight className={`w-4 h-4 ${isSelected ? p.text : 'text-slate-400'}`} />
                </div>
                <div className="text-sm font-extrabold text-slate-900">{layer.title}</div>
                <div className="text-xs font-mono text-slate-500 mt-0.5">{layer.bridge}</div>
              </button>
            );
          })}
        </div>

        {/* Right: Detailed Adaptation Blueprint */}
        <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm flex flex-col justify-between gap-3.5">
          <div>
            <div className="flex items-center justify-between gap-2 mb-3">
              <span className={`text-xs font-mono font-bold uppercase px-2.5 py-1 rounded-full border ${palette.pill}`}>
                {current.tag}
              </span>
              <span className="text-xs font-mono text-slate-500">{current.bridge}</span>
            </div>
            <h3 className="text-xl font-extrabold text-slate-900 mb-3">{current.title}</h3>

            <div className="space-y-3">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                <div className="text-[11px] font-mono font-bold uppercase text-slate-500 mb-1">
                  1. What Stays Untouched (System of Record)
                </div>
                <p className="text-sm text-slate-800 leading-snug">{current.unchanged}</p>
              </div>

              <div className={`p-3.5 rounded-xl border ${palette.softBox}`}>
                <div className="text-[11px] font-mono font-bold uppercase mb-1">
                  2. Thin Adapter Added
                </div>
                <p className="text-sm leading-snug font-medium">{current.adapter}</p>
              </div>

              <div className="p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-200">
                <div className="text-[11px] font-mono font-bold uppercase text-emerald-700 mb-1">
                  3. Concrete Pattern (Implemented in KU-VC)
                </div>
                <p className="text-sm text-emerald-950 leading-snug">{current.example}</p>
              </div>
            </div>
          </div>

          <div className="pt-2.5 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500 font-mono">
            <span>Incremental migration: 1 credential type at a time</span>
            <span>Zero legacy DB downtime</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function SlideHospitalAI() {
  return (
    <div className="h-full flex flex-col justify-center">
      <SlideHeader
        badge="Architecture · AI + MOSIP Inji"
        headline="Hospital Ecosystem: AI Workflows + MOSIP Inji"
        subline="AI handles messy clinical extraction, privacy guidance, and drift monitoring—while MOSIP Inji handles issuance, wallet consent, verification, and revocation."
        accent="coral"
      />
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <iframe
          srcDoc={hospitalAiVcHtml}
          title="Hospital Ecosystem: AI + MOSIP Inji"
          style={{ width: '100%', height: 'min(560px, calc(100vh - 215px))', border: 0, display: 'block' }}
        />
      </div>
    </div>
  );
}

function SlideDigiLockerArch() {
  return (
    <div className="h-full flex flex-col justify-center">
      <SlideHeader
        badge="Q1 · DigiLocker · Interactive"
        headline="DigiLocker OAuth 2.0 &amp; Federated Pull Architecture"
        subline="Step through MeriPehchaan SSO consent, OAuth 2.0 token exchange, API Setu Document URI pull, and PKI verification."
        accent="violet"
      />
      <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-sm">
        <iframe
          srcDoc={digiLockerArchHtml}
          title="DigiLocker OAuth 2.0 & Federated Pull Architecture"
          style={{ width: '100%', height: 'min(560px, calc(100vh - 215px))', border: 0, display: 'block' }}
        />
      </div>
    </div>
  );
}

const SLIDES = [
  { id: 1, badge: 'Overview', title: 'Verifiable Credentials in Healthcare', accent: 'blue', Component: Slide1 },
  { id: 2, badge: 'Foundations', title: 'Why Verifiable Credentials?', accent: 'blue', Component: Slide2 },
  { id: 3, badge: 'Foundations · Interactive', title: 'Interactive VC Lifecycle & Selective VP', accent: 'blue', Component: SlideLifecycle },
  { id: 4, badge: 'Foundations · Interactive', title: 'Multi-VC Bundling & Selective Presentation', accent: 'blue', Component: SlideVCtoVP },
  { id: 5, badge: 'Foundations · Interactive', title: 'How Two DIDs Work (Holder vs. Thief)', accent: 'blue', Component: SlideTwoDids },
  { id: 6, badge: 'Q1 · Inji', title: 'What is MOSIP Inji?', accent: 'emerald', Component: Slide4 },
  { id: 7, badge: 'Q1 · Inji · Interactive', title: 'Interactive MOSIP Inji Architecture', accent: 'emerald', Component: SlideInjiArch },
  { id: 8, badge: 'Q1 · DigiLocker · Interactive', title: 'Interactive DigiLocker Architecture', accent: 'violet', Component: SlideDigiLockerArch },
  { id: 9, badge: 'Q2 · VC Applications', title: 'Inji vs. DigiLocker Side-by-Side', accent: 'violet', Component: Slide7 },
  { id: 10, badge: 'Q3 · Health Work', title: 'Health Sector Opportunities in Nepal', accent: 'coral', Component: Slide8 },
  { id: 11, badge: 'Q4 · KU Research', title: 'Research Tracks for Kathmandu University', accent: 'indigo', Component: Slide9 },
  { id: 12, badge: 'Adaptation', title: 'Adapting Existing Systems (No Rip-and-Replace)', accent: 'emerald', Component: SlideAdaptation },
  { id: 13, badge: 'Architecture · AI + Inji', title: 'Hospital Ecosystem: AI + MOSIP Inji', accent: 'coral', Component: SlideHospitalAI },
  { id: 14, badge: 'Feasibility', title: 'Quick 1-Day Local Feasibility Check', accent: 'emerald', Component: Slide12 },
  { id: 15, badge: 'Closing Case · Safe Motherhood', title: 'Maternal Referral VC on MOSIP Inji', accent: 'coral', Component: Slide13 },
];

// ============================================================================
// MAIN APPLICATION SHELL — Bright, Sunlit, Energetic Canvas
// ============================================================================
export default function App() {
  const [currentSlide, setCurrentSlide] = useState(0);
  const [direction, setDirection] = useState(1);
  const [showGrid, setShowGrid] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const containerRef = useRef(null);

  const total = SLIDES.length;

  const goToSlide = useCallback(
    (index) => {
      if (index < 0 || index >= total || index === currentSlide) return;
      setDirection(index > currentSlide ? 1 : -1);
      setCurrentSlide(index);
      setShowGrid(false);
    },
    [currentSlide, total]
  );

  const nextSlide = useCallback(() => {
    if (currentSlide < total - 1) {
      setDirection(1);
      setCurrentSlide((s) => s + 1);
    }
  }, [currentSlide, total]);

  const prevSlide = useCallback(() => {
    if (currentSlide > 0) {
      setDirection(-1);
      setCurrentSlide((s) => s - 1);
    }
  }, [currentSlide]);

  const toggleFullscreen = useCallback(() => {
    try {
      if (!document.fullscreenElement) {
        containerRef.current?.requestFullscreen?.();
      } else {
        document.exitFullscreen?.();
      }
    } catch {
      // Fullscreen may be restricted in embedded preview iframes
    }
  }, []);

  useEffect(() => {
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      if (e.key === 'Escape' && showGrid) {
        setShowGrid(false);
        return;
      }
      if (e.key === 'g' || e.key === 'G') {
        e.preventDefault();
        setShowGrid((prev) => !prev);
        return;
      }
      if (showGrid) return;

      if (e.key === 'ArrowRight') {
        e.preventDefault();
        nextSlide();
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        prevSlide();
      } else if (e.key === ' ' && e.target.tagName !== 'BUTTON') {
        e.preventDefault();
        nextSlide();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [nextSlide, prevSlide, showGrid]);

  const activeMeta = SLIDES[currentSlide];
  const ActiveSlideComponent = activeMeta.Component;
  const progressPct = ((currentSlide + 1) / total) * 100;

  return (
    <div
      ref={containerRef}
      className="h-screen w-screen overflow-hidden flex flex-col select-none bg-[#FFFBF5] text-slate-900 relative"
    >
      {/* Subtle Sunlit Radial Gradient Glows */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
        <div className="absolute -top-36 -left-24 w-[420px] h-[420px] rounded-full bg-blue-200/35 blur-3xl" />
        <div className="absolute top-1/4 -right-28 w-[420px] h-[420px] rounded-full bg-emerald-200/30 blur-3xl" />
        <div className="absolute -bottom-36 left-1/3 w-[420px] h-[420px] rounded-full bg-orange-200/30 blur-3xl" />
      </div>

      {/* Slim Animated Gradient Top Progress Bar */}
      <div className="h-1.5 w-full shrink-0 bg-slate-200/80 relative z-20">
        <motion.div
          className="h-full bg-gradient-to-r from-blue-600 via-emerald-500 to-orange-500"
          initial={false}
          animate={{ width: `${progressPct}%` }}
          transition={{ type: 'spring', stiffness: 260, damping: 28 }}
        />
      </div>

      {/* Main 16:9 Presentation Stage */}
      <main className="flex-1 overflow-y-auto overflow-x-hidden flex items-center justify-center px-4 sm:px-8 pt-5 pb-20 relative z-10">
        <div className="w-full max-w-[1200px] h-full max-h-[660px] flex flex-col">
          <AnimatePresence mode="wait" custom={direction}>
            <motion.div
              key={currentSlide}
              custom={direction}
              variants={slideVariants}
              initial="enter"
              animate="center"
              exit="exit"
              className="w-full h-full flex flex-col"
            >
              <ActiveSlideComponent goToSlide={goToSlide} />
            </motion.div>
          </AnimatePresence>
        </div>
      </main>

      {/* Bottom Floating Navigation Bar */}
      <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-30 w-[calc(100%-2rem)] max-w-[680px]">
        <div className="rounded-2xl bg-white/90 backdrop-blur-md border border-slate-200/90 shadow-lg shadow-slate-900/10 px-3 sm:px-4 py-2 flex items-center justify-between gap-2">
          {/* Left: Slide Counter & Grid */}
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs font-extrabold px-2.5 py-1.5 rounded-xl bg-slate-900 text-white">
              {currentSlide + 1} / {total}
            </span>
            <button
              onClick={() => setShowGrid((g) => !g)}
              title="Slide Overview Grid (G)"
              className="px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 hover:border-blue-400 hover:text-blue-600 text-slate-700 text-xs font-bold flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              <Grid className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Grid</span>
            </button>
            <button
              onClick={toggleFullscreen}
              title="Toggle Fullscreen"
              className="p-1.5 rounded-xl border border-slate-200 bg-slate-50 hover:border-blue-400 hover:text-blue-600 text-slate-700 transition-colors cursor-pointer"
            >
              {isFullscreen ? <Minimize2 className="w-3.5 h-3.5" /> : <Maximize2 className="w-3.5 h-3.5" />}
            </button>
          </div>

          {/* Center: Shortcut Hint */}
          <div className="hidden md:flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
            <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-bold">←</span>
            <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-bold">→</span>
            <span>·</span>
            <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-bold">G</span>
          </div>

          {/* Right: Previous / Next */}
          <div className="flex items-center gap-2">
            <motion.button
              whileTap={{ scale: 0.96 }}
              onClick={prevSlide}
              disabled={currentSlide === 0}
              className="px-3.5 py-1.5 rounded-xl border border-slate-200 bg-white hover:border-slate-300 text-slate-800 text-xs sm:text-sm font-bold flex items-center gap-1 transition-all cursor-pointer disabled:opacity-35 disabled:cursor-not-allowed"
            >
              <ChevronLeft className="w-4 h-4" /> Prev
            </motion.button>
            <motion.button
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.96 }}
              onClick={nextSlide}
              disabled={currentSlide === total - 1}
              className="px-4 py-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-emerald-600 hover:from-blue-700 hover:to-emerald-700 text-white text-xs sm:text-sm font-bold flex items-center gap-1 transition-all cursor-pointer disabled:opacity-35 disabled:cursor-not-allowed shadow-sm"
            >
              Next <ChevronRight className="w-4 h-4" />
            </motion.button>
          </div>
        </div>
      </div>

      {/* Slide Overview Grid Modal */}
      <AnimatePresence>
        {showGrid && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 sm:p-8"
            onClick={() => setShowGrid(false)}
          >
            <motion.div
              initial={{ scale: 0.95, opacity: 0, y: 12 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              exit={{ scale: 0.95, opacity: 0, y: 12 }}
              transition={{ type: 'spring', stiffness: 320, damping: 26 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-5xl max-h-[85vh] rounded-3xl bg-[#FFFBF5] border border-slate-200 overflow-hidden flex flex-col shadow-2xl"
            >
              <div className="px-6 py-4 bg-white border-b border-slate-200 flex items-center justify-between">
                <div>
                  <h3 className="text-lg font-extrabold text-slate-900">Slide Overview ({SLIDES.length} Slides)</h3>
                  <p className="text-xs text-slate-500">Click any slide to jump directly · Press Esc to close</p>
                </div>
                <button
                  onClick={() => setShowGrid(false)}
                  className="p-2 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-slate-600 cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="p-6 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {SLIDES.map((s, idx) => {
                  const isCurrent = idx === currentSlide;
                  const p = ACCENTS[s.accent] || ACCENTS.blue;
                  return (
                    <motion.button
                      key={s.id}
                      whileHover={{ y: -2 }}
                      onClick={() => goToSlide(idx)}
                      className={`p-4 rounded-2xl border text-left transition-all cursor-pointer bg-white shadow-sm ${isCurrent ? `${p.ring} shadow-md` : 'border-slate-200 hover:border-blue-300'
                        }`}
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-mono text-xs font-extrabold text-slate-900">
                          {String(s.id).padStart(2, '0')}
                        </span>
                        <span className={`text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-full border ${p.pill}`}>
                          {s.badge}
                        </span>
                      </div>
                      <div className="text-sm font-bold text-slate-800 leading-snug">{s.title}</div>
                    </motion.button>
                  );
                })}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}