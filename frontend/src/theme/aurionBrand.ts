export type LinkStatus = 'confirmed' | 'prepared'

export interface AurionLink {
  id: string
  label: string
  href: string
  status: LinkStatus
}

/**
 * Source references:
 * - aurion-bim-legal-clone/branding_assets/*
 * - aurion-bim-legal-clone/LEGAL_INFO.json
 */
export const aurionBrand = {
  productName: 'Aurion BIM',
  productTagline: 'Do terreno ao orcamento em minutos para operacao BIM comercial.',
  marketingHeadline: 'Demo controlada, previsivel e vendavel para engenheiros e arquitetos de pequenos escritorios.',
  assets: {
    logoPrimary: '/branding/aurion_bim_logo_principal.png',
    iconMark: '/branding/aurion_bim_icon.png',
    siteHero: '/branding/site_hero_aurion_bim.png',
  },
  colors: {
    primary: '#0a3b84',
    secondary: '#1f92d3',
    accent: '#7bc043',
    surfaceBase: '#eef2f7',
    surfaceCard: '#ffffff',
    surfaceMuted: '#e5ebf3',
    border: '#c9d6e6',
    textPrimary: '#0f1f33',
    textMuted: '#516078',
  },
  cta: {
    primaryClass:
      'h-9 px-3 rounded-md text-sm font-medium text-white border border-transparent hover:opacity-95',
    secondaryClass:
      'h-9 px-3 rounded-md text-sm font-medium border bg-white hover:bg-slate-50',
  },
  legal: {
    software: 'Aurion BIM',
    owner: 'Cleber Antonio Dias',
    year: 2025,
    license: 'Proprietary Commercial SaaS - All Rights Reserved',
    contactEmail: 'aurionbim@techie.com',
    officialPresenceLinks: [
      {
        id: 'official_frontend',
        label: 'Frontend oficial',
        href: 'https://huggingface.co/spaces/cadeng/aurion-bim-frontend',
        status: 'confirmed',
      },
      {
        id: 'official_backend',
        label: 'Backend oficial',
        href: 'https://huggingface.co/spaces/cadeng/aurion-bim-backend',
        status: 'confirmed',
      },
    ] satisfies AurionLink[],
    legalLinks: [
      { id: 'terms', label: 'Termos de uso', href: '/legal/terms', status: 'prepared' },
      { id: 'privacy', label: 'Politica de privacidade', href: '/legal/privacy', status: 'prepared' },
      { id: 'commercial', label: 'Condicoes comerciais', href: '/legal/commercial', status: 'prepared' },
      { id: 'licensing', label: 'Licenciamento', href: '/legal/product-spec', status: 'prepared' },
    ] satisfies AurionLink[],
    optionalLinks: [] as AurionLink[],
  },
} as const
