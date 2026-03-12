import { useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import Sidebar from './components/Sidebar'
import Overview from './pages/Overview'
import Metrics from './pages/Metrics'
import Experiments from './pages/Experiments'
import { api } from './api/client'

export default function App() {
  const { data: models } = useQuery({ queryKey: ['models'], queryFn: api.models, refetchInterval: 15000 })
  const [selectedModel, setSelectedModel] = useState(null)

  // Auto-select first model
  if (models?.length && !selectedModel) {
    setSelectedModel(models[0])
  }

  return (
    <div style={{ display: 'flex', minHeight: '100vh' }}>
      <Sidebar models={models} selectedModel={selectedModel} onSelectModel={setSelectedModel} />
      <main style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <Routes>
          <Route path="/" element={<Overview selectedModel={selectedModel} />} />
          <Route path="/metrics" element={<Metrics selectedModel={selectedModel} />} />
          <Route path="/experiments" element={<Experiments models={models} />} />
        </Routes>
      </main>
    </div>
  )
}
