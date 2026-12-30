import React, { useState } from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import * as THREE from 'three'
import { WallTool, SnappingSystem } from './'
import { Button } from '@/components/ui'
import { cn } from '@/utils/cn'

export interface ParametricEditorProps extends React.HTMLAttributes<HTMLDivElement> {
  scene?: THREE.Scene
  onElementCreate?: (element: any) => void
}

export const ParametricEditor: React.FC<ParametricEditorProps> = ({
  className,
  scene,
  onElementCreate,
  ...props
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [activeTool, setActiveTool] = useState<string | null>(null)

  const tools = [
    { id: 'wall', name: t('aurion.wall'), component: WallTool },
    { id: 'floor', name: t('aurion.editor_floor'), component: null }, // Placeholder
    { id: 'roof', name: t('aurion.editor_roof'), component: null }, // Placeholder
    { id: 'door', name: t('aurion.door'), component: null }, // Placeholder
    { id: 'window', name: t('aurion.window'), component: null }, // Placeholder
  ]

  const handleToolSelect = (toolId: string) => {
    setActiveTool(activeTool === toolId ? null : toolId)
  }

  const renderActiveTool = () => {
    if (!activeTool || !scene) return null

    const tool = tools.find(t => t.id === activeTool)
    if (!tool?.component) return null

    const ToolComponent = tool.component
    return (
      <ToolComponent
        scene={scene}
        onWallCreate={onElementCreate}
      />
    )
  }

  return (
    <div className={cn('flex flex-col gap-4', className)} {...props}>
      <div className="flex flex-wrap gap-2">
        {tools.map(tool => (
          <Button
            key={tool.id}
            variant={activeTool === tool.id ? 'default' : 'outline'}
            size="sm"
            onClick={() => handleToolSelect(tool.id)}
            disabled={!tool.component}
          >
            {tool.name}
          </Button>
        ))}
      </div>

      <SnappingSystem scene={scene} />

      {renderActiveTool()}
    </div>
  )
}
