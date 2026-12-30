import React from 'react'
import { translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { ArrowRight, Layers3, Zap } from 'lucide-react'
import { cn } from '@/utils/cn'

interface CanvasHeroCardProps {
  title: string
  detail: string
  actionLabel: string
  actionIcon?: React.ReactNode
  outcome: string
  onAction?: () => void
  className?: string
  visible?: boolean
  nonInteractive?: boolean
}

export const CanvasHeroCard: React.FC<CanvasHeroCardProps> = ({
  title,
  detail,
  actionLabel,
  actionIcon,
  outcome,
  onAction,
  className,
  visible = true,
  nonInteractive = false,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  if (!visible) return null

  return (
    <div className="pointer-events-none absolute inset-0 z-10 flex items-center justify-center">
      <div
        className={cn(
          nonInteractive ? 'pointer-events-none' : 'pointer-events-auto',
          'flex w-[392px] max-w-[calc(100%-3rem)] flex-col items-center justify-center rounded-3xl border border-cyan-200/35 bg-gradient-to-br from-white/96 via-cyan-50/95 to-blue-50/92 p-7 shadow-[0_28px_64px_rgba(15,23,42,0.18)] backdrop-blur-md',
          className
        )}
      >
        <div className="mb-4 rounded-2xl bg-gradient-to-br from-cyan-500 to-blue-500 p-3.5 text-white shadow-lg">
          <Layers3 className="h-8 w-8" />
        </div>

        <h2 className="text-center text-[1.7rem] font-bold leading-tight text-slate-900">{translateServerLabel(title)}</h2>

        <p className="mt-2 text-center text-sm text-slate-600">{translateServerLabel(detail)}</p>

        {nonInteractive ? (
          <div className="mt-6 inline-flex items-center gap-2 rounded-full border border-cyan-200 bg-white/78 px-6 py-3 font-semibold text-cyan-800 shadow-sm">
            {actionIcon || <Zap className="h-4 w-4" />}
            {translateServerLabel(actionLabel)}
          </div>
        ) : (
          <button
            type="button"
            onClick={onAction}
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-cyan-500 to-blue-500 px-6 py-3 font-semibold text-white shadow-lg transition-all hover:scale-105 hover:shadow-xl active:scale-95"
          >
            {actionIcon || <Zap className="h-4 w-4" />}
            {translateServerLabel(actionLabel)}
            <ArrowRight className="h-4 w-4" />
          </button>
        )}

        <div className="mt-5 rounded-full border border-slate-200 bg-white/72 px-4 py-2 text-center text-xs text-slate-600">
          {translateServerLabel(outcome)}
        </div>
      </div>
    </div>
  )
}
