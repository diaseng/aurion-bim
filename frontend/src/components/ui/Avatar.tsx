import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/utils/cn'

const avatarVariants = cva(
  'relative flex shrink-0 overflow-hidden rounded-full',
  {
    variants: {
      size: {
        sm: 'h-8 w-8',
        default: 'h-10 w-10',
        lg: 'h-12 w-12',
      },
    },
    defaultVariants: {
      size: 'default',
    },
  }
)

export interface AvatarProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof avatarVariants> {}

const Avatar = React.forwardRef<HTMLDivElement, AvatarProps>(
  ({ className, size, ...props }, ref) => (
    <div
      ref={ref}
      className={cn(avatarVariants({ size }), className)}
      {...props}
    />
  )
)
Avatar.displayName = 'Avatar'

const AvatarImage = React.forwardRef<
  HTMLImageElement,
  React.ImgHTMLAttributes<HTMLImageElement>
>(({ className, ...props }, ref) => (
  <img
    ref={ref}
    className={cn('aspect-square h-full w-full', className)}
    {...props}
  />
))
AvatarImage.displayName = 'AvatarImage'

const AvatarFallback = React.forwardRef<
  HTMLDivElement,
  React.HTMLAttributes<HTMLDivElement>
>(({ className, ...props }, ref) => (
  <div
    ref={ref}
    className={cn(
      'flex h-full w-full items-center justify-center rounded-full bg-muted text-sm font-medium',
      className
    )}
    {...props}
  />
))
AvatarFallback.displayName = 'AvatarFallback'

interface AvatarComponentProps extends AvatarProps {
  src?: string
  fallback?: string
}

const AvatarComponent = React.forwardRef<HTMLDivElement, AvatarComponentProps>(
  ({ src, fallback, size, ...props }, ref) => {
    useI18nTick() // re-render ao trocar idioma/país
    return (
    <Avatar ref={ref} size={size} {...props}>
      {src ? (
        <AvatarImage src={src} alt={t('aurion.ui_avatar')} />
      ) : (
        <AvatarFallback>{fallback ? translateServerLabel(fallback) : fallback}</AvatarFallback>
      )}
    </Avatar>
    )
  }
)
AvatarComponent.displayName = 'AvatarComponent'

export { Avatar, AvatarImage, AvatarFallback, AvatarComponent as default }