import { Navigate, Route, Routes } from 'react-router-dom'

import { BoardPage } from './pages/BoardPage'
import { GuestPage } from './pages/GuestPage'
import { ReviewPage } from './pages/ReviewPage'

export function App() {
  return (
    <Routes>
      <Route path="/" element={<BoardPage />} />
      <Route path="/rooms/:number" element={<BoardPage />} />
      <Route path="/review" element={<ReviewPage />} />
      <Route path="/guest" element={<GuestPage />} />
      <Route path="*" element={<Navigate replace to="/" />} />
    </Routes>
  )
}
