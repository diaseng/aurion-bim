import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { cn } from '@/utils/cn'

interface CanvasHUDProps {
  title?: string
  currentTool?: string | null
  interactionState?: string | null
  instructions?: string[]
  snapState?: string | null
  gridState?: string | null
  badges?: string[]
  className?: string
}

// Map interaction states to user-friendly guidance messages
function getInteractionGuidance(state: string | null | undefined): string | null {
  if (!state) return null
  
  const guidanceMap: Record<string, string> = {
    idle: t('aurion.hud_idle'),
    tool_selected: t('aurion.hud_tool_selected'),
    drawing: t('aurion.hud_drawing'),
    editing: t('aurion.hud_editing'),
    inspecting: t('aurion.hud_inspecting'),
    selecting: t('aurion.hud_selecting'),
    waiting: t('aurion.hud_waiting'),
  }
  
  return guidanceMap[state.toLowerCase()] || null
}

export const CanvasHUD: React.FC<CanvasHUDProps> = ({
  title,
  currentTool,
  interactionState,
  instructions = [],
  snapState,
  gridState,
  badges = [],
  className,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const visibleInstructions = instructions.filter(Boolean).slice(0, 3)
  const visibleBadges = badges.filter(Boolean).slice(0, 4)
  const guidanceText = getInteractionGuidance(interactionState)

  if (!title && !currentTool && !visibleInstructions.length && !snapState && !gridState && !visibleBadges.length) {
    return null
  }

  return (
    <div
      className={cn(
        'pointer-events-none absolute bottom-4 left-1/2 z-20 w-[620px] max-w-[calc(100%-1.5rem)] -translate-x-1/2 rounded-[24px] border border-slate-700/65 bg-[linear-gradient(180deg,rgba(8,15,31,0.92)_0%,rgba(15,23,42,0.84)_100%)] p-2.5 shadow-[0_20px_60px_rgba(2,6,23,0.34)] backdrop-blur-xl',
        className
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          {title ? (
            <div className="text-[9px] font-semibold uppercase tracking-[0.2em] text-slate-400">
              {translateServerLabel(title)}
            </div>
          ) : null}
          {currentTool ? (
            <div className="mt-1 truncate text-[13px] font-semibold text-white">
              {translateServerLabel(currentTool)}
            </div>
          ) : null}
        </div>

        {guidanceText ? (
          <span className="rounded-full border border-cyan-400/60 bg-cyan-300/15 px-2.5 py-1 text-[10px] font-medium text-cyan-100">
            {guidanceText}
          </span>
        ) : null}
      </div>

      {visibleInstructions.length ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {visibleInstructions.map((instruction) => (
            <span
              key={instruction}
              className="rounded-full border border-slate-700/80 bg-white/6 px-2.5 py-1 text-[10px] text-slate-200"
            >
              {translateServerLabel(instruction)}
            </span>
          ))}
        </div>
      ) : null}

      {(snapState || gridState) ? (
        <div className="mt-2.5 flex flex-wrap gap-2 text-[10px]">
          {snapState ? (
            <span className="rounded-full border border-cyan-300/50 bg-cyan-300/12 px-2.5 py-1 font-medium text-cyan-100">
              {translateServerLabel(snapState)}
            </span>
          ) : null}
          {gridState ? (
            <span className="rounded-full border border-slate-600/80 bg-white/8 px-2.5 py-1 font-medium text-slate-200">
              {translateServerLabel(gridState)}
            </span>
          ) : null}
        </div>
      ) : null}

      {visibleBadges.length ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {visibleBadges.map((badge) => (
            <span
              key={badge}
              className="rounded-full border border-slate-600/80 bg-white/6 px-2.5 py-1 text-[10px] font-medium text-slate-200"
            >
              {translateServerLabel(badge)}
            </span>
          ))}
        </div>
      ) : null}
    </div>
  )
}
