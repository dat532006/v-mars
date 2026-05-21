export type AppLogoVariant = 'header' | 'mark' | 'horizontal';

export interface AppLogoProps {
  variant?: AppLogoVariant;
  compact?: boolean;
  className?: string;
  imageClassName?: string;
}

const LOGO_SRC: Record<AppLogoVariant, string> = {
  header: '/brand/vmars-logo-header-transparent.png',
  mark: '/brand/vmars-logo-mark-transparent.png',
  horizontal: '/brand/vmars-logo-horizontal-transparent.png',
};

const LOGO_SIZE_CLASS: Record<AppLogoVariant, string> = {
  header: 'h-10 w-auto',
  mark: 'h-9 w-9',
  horizontal: 'h-14 w-auto',
};

export function AppLogo({
  variant = 'header',
  compact = false,
  className = '',
  imageClassName = '',
}: AppLogoProps) {
  const resolvedVariant: AppLogoVariant = compact ? 'mark' : variant;

  return (
    <div
      className={`flex items-center shrink-0 ${className}`}
      aria-label="V-MARS"
    >
      <img
        src={LOGO_SRC[resolvedVariant]}
        alt="V-MARS"
        className={`${LOGO_SIZE_CLASS[resolvedVariant]} object-contain ${imageClassName}`}
        draggable={false}
      />
    </div>
  );
}
