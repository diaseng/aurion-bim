import React from 'react'

interface BasicMetricsCardProps {
  label: string
  value: string | number
  hint?: string
}

export const BasicMetricsCard: React.FC<BasicMetricsCardProps> = ({ label, value, hint }) => {
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4">
      <p className="text-sm text-gray-500">{label}</p>
      <p className="text-2xl font-semibold text-gray-900 mt-1">{value}</p>
      {hint ? <p className="text-xs text-gray-500 mt-1">{hint}</p> : null}
    </div>
  )
}

