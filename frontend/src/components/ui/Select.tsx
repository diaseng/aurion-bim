import React, { useState } from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { cva, type VariantProps } from 'class-variance-authority'
import { ChevronDown, Check } from 'lucide-react'
import { cn } from '@/utils/cn'

const selectVariants = cva(
  'flex h-10 w-full items-center justify-between rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50',
  {
    variants: {
      variant: {
        default: '',
        outline: 'border-2',
        ghost: 'border-0 shadow-none',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

export interface SelectProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof selectVariants> {
  options: { value: string; label: string }[]
  value?: string
  onValueChange?: (value: string) => void
  placeholder?: string
}

const Select = React.forwardRef<HTMLDivElement, SelectProps>(
  ({ className, variant, options, value, onValueChange, placeholder, ...props }, ref) => {
    useI18nTick() // re-render ao trocar idioma/país
    const [isOpen, setIsOpen] = useState(false)

    const handleSelect = (selectedValue: string) => {
      onValueChange?.(selectedValue)
      setIsOpen(false)
    }

    const selectedOption = options.find(option => option.value === value)

    return (
      <div ref={ref} className="relative" {...props}>
        <button
          type="button"
          className={cn(selectVariants({ variant }), className)}
          onClick={() => setIsOpen(!isOpen)}
        >
          <span className="truncate">
            {selectedOption ? translateServerLabel(selectedOption.label) : placeholder ? translateServerLabel(placeholder) : t('aurion.ui_select_placeholder')}
          </span>
          <ChevronDown className="h-4 w-4 opacity-50" />
        </button>

        {isOpen && (
          <div className="absolute z-50 w-full mt-1 bg-popover border border-border rounded-md shadow-md">
            <div className="max-h-60 overflow-auto py-1">
              {options.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  className={cn(
                    'w-full px-3 py-2 text-left text-sm hover:bg-accent hover:text-accent-foreground flex items-center justify-between',
                    value === option.value && 'bg-accent text-accent-foreground'
                  )}
                  onClick={() => handleSelect(option.value)}
                >
                  <span>{translateServerLabel(option.label)}</span>
                  {value === option.value && <Check className="h-4 w-4" />}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    )
  }
)
Select.displayName = 'Select'

export { Select }