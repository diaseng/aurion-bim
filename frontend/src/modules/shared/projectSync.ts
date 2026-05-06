import React from 'react'

export function resolveSyncedProjectField(
  currentValue: string | null | undefined,
  previousProjectValue: string | null | undefined,
  nextProjectValue: string | null | undefined
): string {
  const current = String(currentValue || '')
  const previousProject = String(previousProjectValue || '')
  const nextProject = String(nextProjectValue || '')

  if (!nextProject) {
    return current === previousProject ? '' : current
  }

  if (!current || current === previousProject) {
    return nextProject
  }

  return current
}

export function useSyncedProjectField(
  projectValue: string | null | undefined,
  setValue: React.Dispatch<React.SetStateAction<string>>
): void {
  const previousProjectRef = React.useRef(String(projectValue || ''))

  React.useEffect(() => {
    const previousProjectValue = previousProjectRef.current
    const nextProjectValue = String(projectValue || '')

    setValue((currentValue) =>
      resolveSyncedProjectField(currentValue, previousProjectValue, nextProjectValue)
    )

    previousProjectRef.current = nextProjectValue
  }, [projectValue, setValue])
}
