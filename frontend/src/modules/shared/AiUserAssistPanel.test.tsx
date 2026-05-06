/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { AiUserAssistPanel } from './AiUserAssistPanel'

describe('AiUserAssistPanel', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    container = document.createElement('div')
    document.body.appendChild(container)
    root = null
  })

  afterEach(() => {
    if (root) {
      act(() => {
        root?.unmount()
      })
    }
    container.remove()
    vi.restoreAllMocks()
  })

  it('renders context, findings, suggestions, and action callbacks', async () => {
    const onAction = vi.fn()
    const onFindingAction = vi.fn()
    root = createRoot(container)

    await act(async () => {
      root?.render(
        <AiUserAssistPanel
          eyebrow="Minerva"
          title="Assistente contextual"
          message="Contexto real do workspace."
          statusLabel="review ativa"
          contextItems={[
            { label: 'Projeto', value: 'prj_demo', tone: 'ready' },
            { label: 'Revisao', value: 'r0002', tone: 'info' },
          ]}
          findings={[
            {
              title: 'Issue ativa',
              detail: 'Parede sem janela.',
              severity: 'medium',
              impact: 'O ambiente perde ventilacao e leitura de fachada.',
              actionLabel: 'Adicionar janela',
              onAction: onFindingAction,
            },
          ]}
          suggestions={['Adicionar janela', 'Recalcular custo']}
          actions={[
            { label: 'Atualizar contexto', onClick: onAction, variant: 'outline' },
          ]}
        />
      )
    })

    expect(container.textContent).toContain('Assistente contextual')
    expect(container.textContent).toContain('Projeto')
    expect(container.textContent).toContain('prj_demo')
    expect(container.textContent).toContain('Parede sem janela.')
    expect(container.textContent).toContain('O ambiente perde ventilacao e leitura de fachada.')
    expect(container.textContent).toContain('Adicionar janela')

    const actionButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Atualizar contexto')
    )
    const findingButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Adicionar janela')
    )
    expect(actionButton).toBeTruthy()
    expect(findingButton).toBeTruthy()

    await act(async () => {
      actionButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await act(async () => {
      findingButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(onAction).toHaveBeenCalledTimes(1)
    expect(onFindingAction).toHaveBeenCalledTimes(1)
  })
})
