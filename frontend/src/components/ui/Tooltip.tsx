import React from 'react'
import { translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/utils/cn'

const tooltipVariants = cva(
  'z-50 overflow-hidden rounded-md border bg-popover px-3 py-1.5 text-sm text-popover-foreground shadow-md animate-in fade-in-0 zoom-in-95 data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=closed]:zoom-out-95 data-[side=bottom]:slide-in-from-top-2 data-[side=left]:slide-in-from-right-2 data-[side=right]:slide-in-from-left-2 data-[side=top]:slide-in-from-bottom-2',
  {
    variants: {
      variant: {
        default: '',
        destructive: 'border-destructive bg-destructive text-destructive-foreground',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface TooltipProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof tooltipVariants> {}

const Tooltip = React.forwardRef<HTMLDivElement, TooltipProps>(
  ({ className, variant, ...props }, ref) => (
    <div
      ref={ref}
      className={cn(tooltipVariants({ variant }), className)}
      {...props}
    />
  )
)
Tooltip.displayName = 'Tooltip'

const TooltipTrigger = React.forwardRef<
  HTMLButtonElement,
  React.ButtonHTMLAttributes<HTMLButtonElement>
>(({ className, ...props }, ref) => (
  <button
    ref={ref}
    className={cn('cursor-pointer', className)}
    {...props}
  />
))
TooltipTrigger.displayName = 'TooltipTrigger'

const TooltipContent = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, ...props }, ref) => (
  <div
    ref={ref}
    className={cn(tooltipVariants(), className)}
    {...props}
  />
))
TooltipContent.displayName = 'TooltipContent'

interface TooltipComponentProps {
  content: string
  children: React.ReactNode
  side?: 'top' | 'right' | 'bottom' | 'left'
  variant?: VariantProps<typeof tooltipVariants>['variant']
}

const TooltipComponent = ({
  content,
  children,
  side = 'top',
  variant = 'default'
}: TooltipComponentProps) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [isVisible, setIsVisible] = React.useState(false)

  return (
    <div className="relative inline-block">
      <div
        onMouseEnter={() => setIsVisible(true)}
        onMouseLeave={() => setIsVisible(false)}
      >
        {children}
      </div>
      {isVisible && (
        <div
          className={cn(
            'absolute z-50 px-2 py-1 text-xs font-medium text-white bg-gray-900 rounded shadow-lg',
            {
              'top-0 left-1/2 transform -translate-x-1/2 -translate-y-full': side === 'top',
              'right-0 top-1/2 transform translate-x-full -translate-y-1/2': side === 'right',
              'bottom-0 left-1/2 transform -translate-x-1/2 translate-y-full': side === 'bottom',
              'left-0 top-1/2 transform -translate-x-full -translate-y-1/2': side === 'left',
            }
          )}
        >
          {translateServerLabel(content)}
          <div
            className={cn(
              'absolute w-2 h-2 bg-gray-900 transform rotate-45',
              {
                'top-full left-1/2 -translate-x-1/2 -mt-1': side === 'top',
                'left-full top-1/2 -translate-y-1/2 -ml-1': side === 'right',
                'bottom-full left-1/2 -translate-x-1/2 -mb-1': side === 'bottom',
                'right-full top-1/2 -translate-y-1/2 -mr-1': side === 'left',
              }
            )}
          />
        </div>
      )}
    </div>
  )
}

export { Tooltip, TooltipTrigger, TooltipContent, TooltipComponent }