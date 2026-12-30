import React from 'react'
import { translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { cn } from '@/utils/cn'

export interface InputProps
  extends React.InputHTMLAttributes<HTMLInputElement> {}

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, type, placeholder, title, 'aria-label': ariaLabel, ...props }, ref) => {
    useI18nTick() // re-render ao trocar idioma/país
    return (
      <input
        type={type}
        className={cn(
          'flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm shadow-sm transition-[border-color,box-shadow] duration-150 ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50',
          className
        )}
        ref={ref}
        placeholder={placeholder ? translateServerLabel(placeholder) : placeholder}
        title={title ? translateServerLabel(title) : title}
        aria-label={ariaLabel ? translateServerLabel(ariaLabel) : ariaLabel}
        {...props}
      />
    )
  }
)
Input.displayName = 'Input'

export { Input }
