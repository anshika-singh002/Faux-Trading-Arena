"use client";

import { Suspense, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  BookOpen, Search, X, ArrowLeft, ArrowRight, ChevronRight,
  ChevronDown, Compass, TrendingUp, Briefcase, FlaskConical,
  Cpu, Trophy, User, Lightbulb, Info, AlertTriangle,
  ExternalLink, Clock, ListChecks, ShieldAlert,
} from "lucide-react";
import {
  MANUAL_CATEGORIES,
  MANUAL_TOPICS,
  getCategoryById,
  getTopicById,
  searchManualTopics,
  type ManualCategory,
  type ManualCategoryId,
  type ManualTopic,
} from "@/lib/manual-data";
import { ManualIllustration } from "@/components/manual/ManualIllustration";

function CategoryIcon({
  name,
  size = 16,
}: {
  name: ManualCategory["iconName"];
  size?: number;
}) {
  switch (name) {
    case "Compass":
      return <Compass size={size} />;
    case "TrendingUp":
      return <TrendingUp size={size} />;
    case "Briefcase":
      return <Briefcase size={size} />;
    case "FlaskConical":
      return <FlaskConical size={size} />;
    case "Cpu":
      return <Cpu size={size} />;
    case "Trophy":
      return <Trophy size={size} />;
    case "User":
      return <User size={size} />;
  }
}

function CalloutBox({
  type,
  title,
  text,
}: {
  type: "tip" | "note" | "warning";
  title: string;
  text: string;
}) {
  const styles = {
    tip: {
      border: "var(--color-brand)",
      bg: "var(--color-brand-subtle)",
      color: "var(--color-brand)",
      icon: <Lightbulb size={16} />,
    },
    note: {
      border: "var(--color-info)",
      bg: "var(--color-info-dim)",
      color: "var(--color-info)",
      icon: <Info size={16} />,
    },
    warning: {
      border: "var(--color-warning)",
      bg: "var(--color-warning-dim)",
      color: "var(--color-warning)",
      icon: <AlertTriangle size={16} />,
    },
  }[type];

  return (
    <div
      style={{
        background: styles.bg,
        border: `1px solid ${styles.border}`,
        borderLeft: `4px solid ${styles.border}`,
        borderRadius: "var(--radius-lg)",
        padding: "0.875rem 1rem",
        display: "flex",
        gap: "0.75rem",
        alignItems: "flex-start",
      }}
    >
      <span style={{ color: styles.color, flexShrink: 0, marginTop: 2 }}>{styles.icon}</span>
      <div>
        <div style={{ fontSize: "0.8125rem", fontWeight: 700, color: "var(--color-text)", marginBottom: 2 }}>
          {title}
        </div>
        <div style={{ fontSize: "0.8125rem", color: "var(--color-text-2)", lineHeight: 1.55 }}>
          {text}
        </div>
      </div>
    </div>
  );
}

function TableOfContents({
  activeTopicId,
  activeCategory,
  onSelectTopic,
  onSelectOverview,
}: {
  activeTopicId: string | null;
  activeCategory: ManualCategoryId | "all";
  onSelectTopic: (id: string) => void;
  onSelectOverview: (cat?: ManualCategoryId | "all") => void;
}) {
  const [expanded, setExpanded] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(MANUAL_CATEGORIES.map((c) => [c.id, true]))
  );

  function toggleCategory(id: string) {
    setExpanded((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  return (
    <div
      className="surface"
      style={{
        borderRadius: "var(--radius-xl)",
        padding: "1rem",
        position: "sticky",
        top: 72,
        maxHeight: "calc(100vh - 96px)",
        overflowY: "auto",
      }}
    >
      <div
        style={{
          fontSize: "0.6875rem",
          fontWeight: 700,
          textTransform: "uppercase",
          letterSpacing: "0.08em",
          color: "var(--color-text-3)",
          marginBottom: "0.625rem",
          padding: "0 0.25rem",
        }}
      >
        Table of Contents
      </div>

      <button
        type="button"
        onClick={() => onSelectOverview("all")}
        style={{
          width: "100%",
          display: "flex",
          alignItems: "center",
          gap: "0.5rem",
          padding: "0.5rem 0.625rem",
          borderRadius: "var(--radius-md)",
          border: "none",
          cursor: "pointer",
          fontFamily: "inherit",
          fontSize: "0.8125rem",
          fontWeight: !activeTopicId && activeCategory === "all" ? 600 : 500,
          background:
            !activeTopicId && activeCategory === "all"
              ? "var(--color-brand-muted)"
              : "transparent",
          color:
            !activeTopicId && activeCategory === "all"
              ? "var(--color-brand)"
              : "var(--color-text-2)",
          marginBottom: "0.625rem",
          textAlign: "left",
        }}
      >
        <BookOpen size={14} />
        Manual Overview
      </button>

      <div style={{ display: "flex", flexDirection: "column", gap: "0.375rem" }}>
        {MANUAL_CATEGORIES.map((cat) => {
          const catTopics = MANUAL_TOPICS.filter((t) => t.categoryId === cat.id);
          const isOpen = expanded[cat.id] ?? true;
          const hasActiveTopic = catTopics.some((t) => t.id === activeTopicId);

          return (
            <div key={cat.id}>
              <button
                type="button"
                onClick={() => toggleCategory(cat.id)}
                style={{
                  width: "100%",
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  padding: "0.4375rem 0.5rem",
                  background: "none",
                  border: "none",
                  cursor: "pointer",
                  fontFamily: "inherit",
                  color: hasActiveTopic ? "var(--color-brand)" : "var(--color-text)",
                  fontSize: "0.8125rem",
                  fontWeight: 600,
                  textAlign: "left",
                  borderRadius: "var(--radius-sm)",
                }}
              >
                <span style={{ color: hasActiveTopic ? "var(--color-brand)" : "var(--color-text-3)", display: "flex" }}>
                  <CategoryIcon name={cat.iconName} size={14} />
                </span>
                <span style={{ flex: 1 }}>{cat.title}</span>
                {isOpen ? <ChevronDown size={13} style={{ color: "var(--color-text-3)" }} /> : <ChevronRight size={13} style={{ color: "var(--color-text-3)" }} />}
              </button>

              {isOpen && (
                <div
                  style={{
                    marginLeft: "0.625rem",
                    paddingLeft: "0.625rem",
                    borderLeft: "1px solid var(--color-border-dim)",
                    display: "flex",
                    flexDirection: "column",
                    gap: 2,
                    marginTop: 2,
                    marginBottom: 4,
                  }}
                >
                  {catTopics.map((topic) => {
                    const isActive = activeTopicId === topic.id;
                    return (
                      <button
                        key={topic.id}
                        type="button"
                        onClick={() => onSelectTopic(topic.id)}
                        style={{
                          width: "100%",
                          padding: "0.35rem 0.5rem",
                          borderRadius: "var(--radius-sm)",
                          border: "none",
                          cursor: "pointer",
                          fontFamily: "inherit",
                          fontSize: "0.75rem",
                          fontWeight: isActive ? 600 : 400,
                          textAlign: "left",
                          background: isActive ? "var(--color-surface-2)" : "transparent",
                          color: isActive ? "var(--color-brand)" : "var(--color-text-3)",
                          transition: "all var(--transition-fast)",
                        }}
                      >
                        {topic.title}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

function TopicDetailView({
  topic,
  onSelectTopic,
  onBackToOverview,
}: {
  topic: ManualTopic;
  onSelectTopic: (id: string) => void;
  onBackToOverview: () => void;
}) {
  const category = getCategoryById(topic.categoryId);
  const currentIdx = MANUAL_TOPICS.findIndex((t) => t.id === topic.id);
  const prevTopic = currentIdx > 0 ? MANUAL_TOPICS[currentIdx - 1] : null;
  const nextTopic =
    currentIdx >= 0 && currentIdx < MANUAL_TOPICS.length - 1
      ? MANUAL_TOPICS[currentIdx + 1]
      : null;

  const relatedTopics = topic.relatedIds
    .map((id) => getTopicById(id))
    .filter((t): t is ManualTopic => !!t);

  return (
    <article className="animate-fade-in">
      {/* Top breadcrumb / actions */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "0.75rem",
          flexWrap: "wrap",
          marginBottom: "1.25rem",
        }}
      >
        <button
          type="button"
          onClick={onBackToOverview}
          className="btn btn-ghost btn-sm"
        >
          <ArrowLeft size={14} /> Back to Overview
        </button>

        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
          {category && (
            <span className="badge badge-brand">
              <CategoryIcon name={category.iconName} size={12} />
              {category.title}
            </span>
          )}
          <span className="badge badge-neutral">
            <Clock size={11} />
            {topic.readTime} read
          </span>
          {topic.routePath && (
            <Link href={topic.routePath} className="btn btn-primary btn-sm">
              {topic.routeLabel ?? "Open Feature"}
              <ExternalLink size={12} />
            </Link>
          )}
        </div>
      </div>

      {/* Main content card */}
      <div
        className="surface"
        style={{
          borderRadius: "var(--radius-xl)",
          padding: "1.75rem",
          marginBottom: "1.25rem",
        }}
      >
        <h2 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.5rem" }}>
          {topic.title}
        </h2>
        <p style={{ fontSize: "0.9375rem", color: "var(--color-text-2)", marginBottom: "1.25rem" }}>
          {topic.overview}
        </p>

        {/* UI Illustration */}
        <ManualIllustration id={topic.illustrationId} />

        {/* Numbered Steps */}
        <div style={{ marginBottom: "1.75rem" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.5rem",
              fontSize: "0.875rem",
              fontWeight: 700,
              color: "var(--color-text)",
              marginBottom: "1rem",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
            }}
          >
            <ListChecks size={16} style={{ color: "var(--color-brand)" }} />
            Step-by-Step Instructions
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
            {topic.steps.map((step, index) => (
              <div
                key={step.title}
                style={{
                  display: "flex",
                  gap: "0.875rem",
                  background: "var(--color-bg-elevated)",
                  border: "1px solid var(--color-border)",
                  borderRadius: "var(--radius-lg)",
                  padding: "1rem 1.125rem",
                }}
              >
                <div
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: "50%",
                    background: "var(--color-brand-muted)",
                    border: "1px solid var(--color-brand)",
                    color: "var(--color-brand)",
                    fontFamily: "var(--font-mono)",
                    fontWeight: 700,
                    fontSize: "0.8125rem",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    flexShrink: 0,
                  }}
                >
                  {index + 1}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontWeight: 600, fontSize: "0.9375rem", color: "var(--color-text)", marginBottom: 4 }}>
                    {step.title}
                  </div>
                  <p style={{ fontSize: "0.875rem", color: "var(--color-text-2)", margin: 0, lineHeight: 1.65 }}>
                    {step.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Relevant UI Buttons, Fields & Actions */}
        {topic.uiElements.length > 0 && (
          <div style={{ marginBottom: "1.75rem" }}>
            <h3
              style={{
                fontSize: "0.875rem",
                fontWeight: 700,
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                marginBottom: "0.875rem",
              }}
            >
              Buttons, Fields &amp; Controls
            </h3>
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
                gap: "0.75rem",
              }}
            >
              {topic.uiElements.map((el) => (
                <div
                  key={el.label}
                  style={{
                    background: "var(--color-bg-elevated)",
                    border: "1px solid var(--color-border)",
                    borderRadius: "var(--radius-md)",
                    padding: "0.75rem 0.875rem",
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.8125rem",
                      fontWeight: 600,
                      color: "var(--color-brand)",
                      marginBottom: 4,
                    }}
                  >
                    {el.label}
                  </div>
                  <div style={{ fontSize: "0.8125rem", color: "var(--color-text-2)", lineHeight: 1.5 }}>
                    {el.role}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Callouts */}
        {topic.callouts.length > 0 && (
          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {topic.callouts.map((c, idx) => (
              <CalloutBox key={idx} type={c.type} title={c.title} text={c.text} />
            ))}
          </div>
        )}
      </div>

      {/* Related tutorials */}
      {relatedTopics.length > 0 && (
        <div
          className="surface"
          style={{
            borderRadius: "var(--radius-xl)",
            padding: "1.25rem 1.5rem",
            marginBottom: "1.25rem",
          }}
        >
          <div
            style={{
              fontSize: "0.75rem",
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              color: "var(--color-text-3)",
              marginBottom: "0.75rem",
            }}
          >
            Related Tutorials
          </div>
          <div style={{ display: "flex", gap: "0.625rem", flexWrap: "wrap" }}>
            {relatedTopics.map((rel) => (
              <button
                key={rel.id}
                type="button"
                onClick={() => onSelectTopic(rel.id)}
                className="btn btn-ghost btn-sm"
                style={{ fontFamily: "inherit" }}
              >
                {rel.title}
                <ArrowRight size={12} />
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Sequential Back / Next Navigation */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
          gap: "0.875rem",
        }}
      >
        {prevTopic ? (
          <button
            type="button"
            onClick={() => onSelectTopic(prevTopic.id)}
            className="surface"
            style={{
              borderRadius: "var(--radius-lg)",
              padding: "1rem 1.125rem",
              cursor: "pointer",
              textAlign: "left",
              fontFamily: "inherit",
              display: "flex",
              alignItems: "center",
              gap: "0.75rem",
              transition: "border-color var(--transition-fast)",
            }}
          >
            <ArrowLeft size={16} style={{ color: "var(--color-brand)", flexShrink: 0 }} />
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Back
              </div>
              <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--color-text)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {prevTopic.title}
              </div>
            </div>
          </button>
        ) : (
          <button
            type="button"
            onClick={onBackToOverview}
            className="surface"
            style={{
              borderRadius: "var(--radius-lg)",
              padding: "1rem 1.125rem",
              cursor: "pointer",
              textAlign: "left",
              fontFamily: "inherit",
              display: "flex",
              alignItems: "center",
              gap: "0.75rem",
            }}
          >
            <ArrowLeft size={16} style={{ color: "var(--color-brand)", flexShrink: 0 }} />
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Back
              </div>
              <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--color-text)" }}>
                User Manual Overview
              </div>
            </div>
          </button>
        )}

        {nextTopic ? (
          <button
            type="button"
            onClick={() => onSelectTopic(nextTopic.id)}
            className="surface"
            style={{
              borderRadius: "var(--radius-lg)",
              padding: "1rem 1.125rem",
              cursor: "pointer",
              textAlign: "right",
              fontFamily: "inherit",
              display: "flex",
              alignItems: "center",
              justifyContent: "flex-end",
              gap: "0.75rem",
              transition: "border-color var(--transition-fast)",
            }}
          >
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Next
              </div>
              <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--color-text)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {nextTopic.title}
              </div>
            </div>
            <ArrowRight size={16} style={{ color: "var(--color-brand)", flexShrink: 0 }} />
          </button>
        ) : (
          <button
            type="button"
            onClick={onBackToOverview}
            className="surface"
            style={{
              borderRadius: "var(--radius-lg)",
              padding: "1rem 1.125rem",
              cursor: "pointer",
              textAlign: "right",
              fontFamily: "inherit",
              display: "flex",
              alignItems: "center",
              justifyContent: "flex-end",
              gap: "0.75rem",
            }}
          >
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)", textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Finished
              </div>
              <div style={{ fontSize: "0.875rem", fontWeight: 600, color: "var(--color-text)" }}>
                Return to Overview
              </div>
            </div>
            <BookOpen size={16} style={{ color: "var(--color-brand)", flexShrink: 0 }} />
          </button>
        )}
      </div>
    </article>
  );
}

function ManualContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const topicParam = searchParams.get("topic");
  const activeTopic = topicParam ? getTopicById(topicParam) ?? null : null;

  const [query, setQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<ManualCategoryId | "all">("all");
  const [mobileTocOpen, setMobileTocOpen] = useState(false);

  const matchingTopics = useMemo(() => {
    const byQuery = searchManualTopics(query);
    if (selectedCategory === "all" || query.trim() !== "") return byQuery;
    return byQuery.filter((t) => t.categoryId === selectedCategory);
  }, [query, selectedCategory]);

  const visibleCategories = useMemo(() => {
    if (query.trim()) {
      const catSet = new Set(matchingTopics.map((t) => t.categoryId));
      return MANUAL_CATEGORIES.filter((c) => catSet.has(c.id));
    }
    if (selectedCategory === "all") return MANUAL_CATEGORIES;
    return MANUAL_CATEGORIES.filter((c) => c.id === selectedCategory);
  }, [matchingTopics, query, selectedCategory]);

  function openTopic(id: string) {
    setMobileTocOpen(false);
    router.push(`/manual?topic=${encodeURIComponent(id)}`);
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  function backToOverview(cat?: ManualCategoryId | "all") {
    setMobileTocOpen(false);
    if (cat) setSelectedCategory(cat);
    if (topicParam) router.push("/manual");
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }

  return (
    <div style={{ maxWidth: 1220, margin: "0 auto", paddingBottom: "2rem" }}>
      {/* Hero / Welcoming Header */}
      <div
        className="surface"
        style={{
          borderRadius: "var(--radius-xl)",
          padding: "1.75rem",
          marginBottom: "1.5rem",
          background: "linear-gradient(135deg, var(--color-surface) 0%, var(--color-bg-elevated) 100%)",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "1rem",
            flexWrap: "wrap",
            marginBottom: "0.75rem",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "0.625rem" }}>
            <div
              style={{
                width: 36,
                height: 36,
                borderRadius: "var(--radius-md)",
                background: "var(--color-brand-muted)",
                border: "1px solid var(--color-brand)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                color: "var(--color-brand)",
                flexShrink: 0,
              }}
            >
              <BookOpen size={18} />
            </div>
            <div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-brand)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em" }}>
                In-App User Manual
              </div>
              <h1 style={{ fontSize: "clamp(1.375rem, 3vw, 1.875rem)", fontWeight: 700, margin: 0 }}>
                Welcome to Faux Trading Arena
              </h1>
            </div>
          </div>

          <span className="badge badge-warning" style={{ fontSize: "0.75rem" }}>
            <ShieldAlert size={12} />
            Virtual Funds Only · Educational Simulator
          </span>
        </div>

        <p style={{ fontSize: "0.9375rem", color: "var(--color-text-2)", maxWidth: 780, margin: "0 0 1.25rem" }}>
          Learn how to navigate Faux Trading Arena, place virtual orders across 51 Indian NSE stocks with ₹1 crore in simulated cash, backtest rule-based strategies, and interpret AI and risk tools safely.
        </p>

        {/* Search Bar */}
        <div style={{ position: "relative", maxWidth: 560 }}>
          <Search
            size={16}
            style={{
              position: "absolute",
              left: 14,
              top: "50%",
              transform: "translateY(-50%)",
              color: "var(--color-text-3)",
              pointerEvents: "none",
            }}
          />
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              if (activeTopic) router.push("/manual");
            }}
            placeholder="Search help topics (e.g. limit order, backtest, risk profile, reset)…"
            aria-label="Search User Manual topics"
            className="input-base"
            style={{ paddingLeft: 40, paddingRight: query ? 36 : 14 }}
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery("")}
              aria-label="Clear search"
              style={{
                position: "absolute",
                right: 10,
                top: "50%",
                transform: "translateY(-50%)",
                background: "none",
                border: "none",
                cursor: "pointer",
                color: "var(--color-text-3)",
                display: "flex",
                padding: 4,
              }}
            >
              <X size={15} />
            </button>
          )}
        </div>
      </div>

      {/* Mobile Table of Contents toggle */}
      <div className="lg:hidden" style={{ marginBottom: "1rem" }}>
        <button
          type="button"
          onClick={() => setMobileTocOpen((v) => !v)}
          className="surface"
          style={{
            width: "100%",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "0.75rem 1rem",
            borderRadius: "var(--radius-lg)",
            cursor: "pointer",
            fontFamily: "inherit",
            color: "var(--color-text)",
            fontSize: "0.875rem",
            fontWeight: 600,
          }}
        >
          <span style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <BookOpen size={15} style={{ color: "var(--color-brand)" }} />
            {activeTopic ? `Topic: ${activeTopic.title}` : "Browse Categories & Topics"}
          </span>
          <ChevronDown
            size={16}
            style={{
              color: "var(--color-text-3)",
              transform: mobileTocOpen ? "rotate(180deg)" : "none",
              transition: "transform var(--transition-fast)",
            }}
          />
        </button>

        {mobileTocOpen && (
          <div style={{ marginTop: "0.5rem" }}>
            <TableOfContents
              activeTopicId={activeTopic?.id ?? null}
              activeCategory={selectedCategory}
              onSelectTopic={openTopic}
              onSelectOverview={backToOverview}
            />
          </div>
        )}
      </div>

      {/* Main two-column workspace: TOC (desktop) + Overview or Tutorial */}
      <div className="layout-manual">
        <aside className="hidden lg:block">
          <TableOfContents
            activeTopicId={activeTopic?.id ?? null}
            activeCategory={selectedCategory}
            onSelectTopic={openTopic}
            onSelectOverview={backToOverview}
          />
        </aside>

        <section style={{ minWidth: 0 }}>
          {activeTopic && !query.trim() ? (
            <TopicDetailView
              topic={activeTopic}
              onSelectTopic={openTopic}
              onBackToOverview={() => backToOverview()}
            />
          ) : (
            <div>
              {/* Category Filter Pills (hidden during active search) */}
              {!query.trim() && (
                <div
                  style={{
                    display: "flex",
                    gap: "0.5rem",
                    flexWrap: "wrap",
                    marginBottom: "1.25rem",
                  }}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedCategory("all")}
                    style={{
                      padding: "0.375rem 0.875rem",
                      borderRadius: "var(--radius-full)",
                      border: "1px solid",
                      borderColor: selectedCategory === "all" ? "var(--color-brand)" : "var(--color-border)",
                      background: selectedCategory === "all" ? "var(--color-brand-muted)" : "var(--color-surface)",
                      color: selectedCategory === "all" ? "var(--color-brand)" : "var(--color-text-2)",
                      fontSize: "0.8125rem",
                      fontWeight: selectedCategory === "all" ? 600 : 400,
                      cursor: "pointer",
                      fontFamily: "inherit",
                    }}
                  >
                    All Categories ({MANUAL_TOPICS.length})
                  </button>
                  {MANUAL_CATEGORIES.map((cat) => (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => setSelectedCategory(cat.id)}
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "0.375rem",
                        padding: "0.375rem 0.875rem",
                        borderRadius: "var(--radius-full)",
                        border: "1px solid",
                        borderColor: selectedCategory === cat.id ? "var(--color-brand)" : "var(--color-border)",
                        background: selectedCategory === cat.id ? "var(--color-brand-muted)" : "var(--color-surface)",
                        color: selectedCategory === cat.id ? "var(--color-brand)" : "var(--color-text-2)",
                        fontSize: "0.8125rem",
                        fontWeight: selectedCategory === cat.id ? 600 : 400,
                        cursor: "pointer",
                        fontFamily: "inherit",
                      }}
                    >
                      <CategoryIcon name={cat.iconName} size={13} />
                      {cat.title}
                    </button>
                  ))}
                </div>
              )}

              {/* Search summary bar */}
              {query.trim() && (
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    marginBottom: "1.25rem",
                    fontSize: "0.875rem",
                    color: "var(--color-text-2)",
                  }}
                >
                  <span>
                    Found <strong>{matchingTopics.length}</strong> topic{matchingTopics.length === 1 ? "" : "s"} for &ldquo;{query.trim()}&rdquo;
                  </span>
                  <button
                    type="button"
                    onClick={() => setQuery("")}
                    className="btn btn-ghost btn-sm"
                  >
                    Clear search
                  </button>
                </div>
              )}

              {/* Empty search state */}
              {visibleCategories.length === 0 ? (
                <div
                  className="surface"
                  style={{
                    borderRadius: "var(--radius-xl)",
                    padding: "3rem 1.5rem",
                    textAlign: "center",
                  }}
                >
                  <Search size={32} style={{ color: "var(--color-text-3)", margin: "0 auto 0.75rem", display: "block" }} />
                  <h2 style={{ fontSize: "1.125rem", marginBottom: "0.375rem" }}>
                    No matching tutorials found
                  </h2>
                  <p style={{ fontSize: "0.875rem", color: "var(--color-text-3)", marginBottom: "1rem" }}>
                    Try searching for &ldquo;market&rdquo;, &ldquo;limit&rdquo;, &ldquo;portfolio&rdquo;, &ldquo;backtest&rdquo;, or &ldquo;risk&rdquo;.
                  </p>
                  <button type="button" onClick={() => setQuery("")} className="btn btn-primary btn-sm">
                    Show all topics
                  </button>
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
                  {visibleCategories.map((cat) => {
                    const topics = matchingTopics.filter((t) => t.categoryId === cat.id);
                    if (topics.length === 0) return null;

                    return (
                      <div key={cat.id}>
                        <div
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "0.625rem",
                            marginBottom: "0.75rem",
                          }}
                        >
                          <div
                            style={{
                              width: 28,
                              height: 28,
                              borderRadius: "var(--radius-md)",
                              background: "var(--color-surface-2)",
                              border: "1px solid var(--color-border)",
                              display: "flex",
                              alignItems: "center",
                              justifyContent: "center",
                              color: "var(--color-brand)",
                            }}
                          >
                            <CategoryIcon name={cat.iconName} size={15} />
                          </div>
                          <div>
                            <h2 style={{ fontSize: "1.0625rem", fontWeight: 700, margin: 0 }}>
                              {cat.title}
                            </h2>
                            <div style={{ fontSize: "0.75rem", color: "var(--color-text-3)" }}>
                              {cat.description}
                            </div>
                          </div>
                        </div>

                        <div
                          style={{
                            display: "grid",
                            gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
                            gap: "0.875rem",
                          }}
                        >
                          {topics.map((topic) => (
                            <button
                              key={topic.id}
                              type="button"
                              onClick={() => openTopic(topic.id)}
                              className="surface"
                              style={{
                                borderRadius: "var(--radius-lg)",
                                padding: "1.125rem",
                                textAlign: "left",
                                cursor: "pointer",
                                fontFamily: "inherit",
                                display: "flex",
                                flexDirection: "column",
                                justifyContent: "space-between",
                                gap: "0.75rem",
                                transition: "border-color var(--transition-fast), transform var(--transition-fast)",
                              }}
                              onMouseEnter={(e) => {
                                e.currentTarget.style.borderColor = "var(--color-brand)";
                                e.currentTarget.style.transform = "translateY(-1px)";
                              }}
                              onMouseLeave={(e) => {
                                e.currentTarget.style.borderColor = "var(--color-border)";
                                e.currentTarget.style.transform = "none";
                              }}
                            >
                              <div>
                                <div
                                  style={{
                                    fontSize: "0.9375rem",
                                    fontWeight: 600,
                                    color: "var(--color-text)",
                                    marginBottom: "0.375rem",
                                  }}
                                >
                                  {topic.title}
                                </div>
                                <p
                                  style={{
                                    fontSize: "0.8125rem",
                                    color: "var(--color-text-3)",
                                    lineHeight: 1.5,
                                    margin: 0,
                                  }}
                                >
                                  {topic.summary}
                                </p>
                              </div>
                              <div
                                style={{
                                  display: "flex",
                                  alignItems: "center",
                                  justifyContent: "space-between",
                                  fontSize: "0.75rem",
                                  color: "var(--color-text-3)",
                                  paddingTop: "0.5rem",
                                  borderTop: "1px solid var(--color-border-dim)",
                                }}
                              >
                                <span>
                                  {topic.steps.length} steps · {topic.readTime}
                                </span>
                                <span style={{ color: "var(--color-brand)", display: "inline-flex", alignItems: "center", gap: 3, fontWeight: 600 }}>
                                  Read <ArrowRight size={12} />
                                </span>
                              </div>
                            </button>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Educational disclaimer footer */}
              <div
                style={{
                  marginTop: "1.75rem",
                  padding: "0.875rem 1rem",
                  background: "var(--color-bg-elevated)",
                  border: "1px solid var(--color-border)",
                  borderRadius: "var(--radius-lg)",
                  fontSize: "0.75rem",
                  color: "var(--color-text-3)",
                  display: "flex",
                  gap: "0.5rem",
                  alignItems: "flex-start",
                }}
              >
                <Info size={14} style={{ flexShrink: 0, marginTop: 1, color: "var(--color-brand)" }} />
                <span>
                  All trades in Faux Trading Arena use virtual funds (₹1 crore starting balance) with no real money at risk. AI signals, sentiment tags, backtests, and Virtual Investment Advisor allocations are for educational purposes only and do not guarantee future returns or constitute financial advice.
                </span>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export default function ManualPage() {
  return (
    <Suspense
      fallback={
        <div style={{ maxWidth: 1220, margin: "0 auto", padding: "2rem", color: "var(--color-text-3)", fontSize: "0.875rem" }}>
          Loading User Manual…
        </div>
      }
    >
      <ManualContent />
    </Suspense>
  );
}
