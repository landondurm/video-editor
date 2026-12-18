import React from "react";
import { AbsoluteFill, Sequence, useVideoConfig } from "remotion";
import { Screen } from "./Screen";
import { Text, Disclaimer } from "./Text";
import { Steps } from "./Steps";
import { Captions } from "./Captions";
import { EndCard } from "./EndCard";
import { LayerDur, LayerCut } from "./ui";
import { Setup, Dash, Leads, Sms, Editor, AskButton, LeadsFull } from "./AppUI";
import { PhoneStory, QuoteForm, GoTap, BuildSteps, DomainConnect, PhoneLead } from "./AppUI2";
import { TopSearch, TopDated, TopSite, Backdrop, Page, ArrowDown, Strip } from "./AppUI3";
import { Code } from "./Code";
import { Word } from "./Word";
import { PCard, PStack, PCounter, PBars, PHistory, PCaps } from "./Portrait";
import { VChoice, VTen, VYears, VDecision, VGauge, VGut, VNoLook, VLadder, VExperience, VWrite, VBroken, VPlan, VCatch, VFork, VCompare, VByHand, VAhead, VSlow, VMachine, VNotMore, VBrowser } from "./Viz";
import { AChat, ACounter, AVersus, AFlow, ATrend, ACeiling, APeople, ACheck, AGauge, ACards } from "./Viz2";
import { GLevel, GLadder, GWords, GNodes, GQuiz, GFacts, GBars, GHistory, GSheet, GFlow, GSplit, GCounter, GComment, GStamp } from "./Levels";
import { Site, CursorOver, Bubble, Checklist, Gauge, Icons, Clock, About, Path, Search, Quote, Thought, Counters, Shield } from "./Anim";
import { ZHook, ZText, ZClock, ZIcons, ZThought, ZAbout, ZPath, ZSearch, ZQuote, ZPhone } from "./Short";
import { CxFix, CxPrice, CxWatch, CxBetter, CxEdit, CxStart } from "../fgclean/Clean";      // brent-cleaning-ads (2026-12-07)
import { CxFlip, CxPages, CxReviews, CxLead, CxSteps, CxTrial, CxWait, CxBuild, CxReady, CxApprove, CxFind, CxDomain, CxChat } from "../fgclean/Clean2";
import * as HX from "../fghvac/Trade";                                                       // brent-hvac-ads (2026-12-11)
import { ZFunnel, ZSuggest, ZChat, ZEditor, ZBubble, ZTrack, ZGauge, ZChecklist, ZCode, ZMatch, ZSitemap, ZMeter, ZBuy, ZCounters, ZShield, ZSms, ZToggles, ZBadge, ZInvite, ZGoogle } from "./ShortB";

// Several overlays in one render: layers [{comp, from, dur, props}] (seconds on this render's timeline).
// Captions go last so they sit on top. One transparent ProRes 4444 per stack instead of one per card.
const COMPS: Record<string, React.FC<any>> = { FgScreen: Screen, FgText: Text, FgDisclaimer: Disclaimer, FgSteps: Steps,
  FgCaptions: Captions, FgEndCard: EndCard,
  FgSetup: Setup, FgDash: Dash, FgLeads: Leads, FgSms: Sms, FgEditor: Editor, FgAsk: AskButton, FgLeadsFull: LeadsFull,
  FgPhoneStory: PhoneStory, FgQuote: QuoteForm, FgGoTap: GoTap, FgBuild: BuildSteps, FgDomain: DomainConnect, FgPhoneLead: PhoneLead,
  FgTopSearch: TopSearch, FgTopDated: TopDated, FgTopSite: TopSite, FgBackdrop: Backdrop, FgPage: Page, FgArrowDown: ArrowDown, FgStrip: Strip, FgCode: Code, FgWord: Word,
  FgSite: Site, FgCursor: CursorOver, FgBubble: Bubble, FgChecklist: Checklist, FgGauge: Gauge, FgIcons: Icons, FgClock: Clock, FgAbout: About,
  FgPath: Path, FgSearch: Search, FgQuote2: Quote, FgThought: Thought, FgCounters: Counters, FgShield: Shield,
  PCard, PStack, PCounter, PBars, PHistory, PCaps,
  VChoice, VTen, VYears, VDecision, VGauge, VGut, VNoLook, VLadder, VExperience, VWrite, VBroken, VPlan, VCatch, VFork, VCompare, VByHand, VAhead, VSlow, VMachine, VNotMore, VBrowser,
  AChat, ACounter, AVersus, AFlow, ATrend, ACeiling, APeople, ACheck, AGauge, ACards,
  GLevel, GLadder, GWords, GNodes, GQuiz, GFacts, GBars, GHistory, GSheet, GFlow, GSplit, GCounter, GComment, GStamp,
  ZHook, ZText, ZClock, ZIcons, ZThought, ZAbout, ZPath, ZSearch, ZQuote, ZPhone,
  ZFunnel, ZSuggest, ZChat, ZEditor, ZBubble, ZTrack, ZGauge, ZChecklist, ZCode, ZMatch, ZSitemap, ZMeter, ZBuy, ZCounters, ZShield, ZSms, ZToggles, ZBadge, ZInvite, ZGoogle,
  CxFix, CxPrice, CxWatch, CxBetter, CxEdit, CxStart,
  CxFlip, CxPages, CxReviews, CxLead, CxSteps, CxTrial, CxWait, CxBuild, CxReady, CxApprove, CxFind, CxDomain, CxChat,
  ...Object.fromEntries(Object.entries(HX).filter(([k]) => k.startsWith("Hx")).map(([k, C]) => [k, HX.withNiche(C as React.FC<any>)])) };
export type Layer = { comp: string; from: number; dur: number; props: Record<string, unknown>; noIn?: boolean; noOut?: boolean; slideIn?: boolean; slideOut?: boolean };

export const Stack: React.FC<{ layers: Layer[] }> = ({ layers }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {layers.map((l, i) => {
        const C = COMPS[l.comp];
        return (
          // frames from the rounded END, not a separately rounded length: back-to-back layers then butt exactly (a
          // rounded length could leave a one-frame gap at a hard cut — Brent flashed through at ~1:38, round 2)
          <Sequence key={i} from={Math.round(l.from * fps)} durationInFrames={Math.max(1, Math.round((l.from + l.dur) * fps) - Math.round(l.from * fps))} layout="none">
            <LayerDur.Provider value={l.dur}><LayerCut.Provider value={{ noIn: l.noIn, noOut: l.noOut, slideIn: l.slideIn, slideOut: l.slideOut }}><C {...l.props} /></LayerCut.Provider></LayerDur.Provider>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
