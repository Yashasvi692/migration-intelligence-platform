import { lazy, Suspense } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { AppLayout } from './layouts/AppLayout';
import { DashboardPage } from './pages/dashboard/DashboardPage';
import { Loading } from './components/Loading';

const CreateProjectPage = lazy(() => import('./pages/projects/CreateProjectPage'));
const ProjectOverviewPage = lazy(() => import('./pages/projects/ProjectOverviewPage'));
const KnowledgeBrowserPage = lazy(() => import('./pages/knowledge/KnowledgeBrowserPage'));
const KnowledgeDetailPage = lazy(() => import('./pages/knowledge/KnowledgeDetailPage'));
const IntelligenceDashboardPage = lazy(
  () => import('./pages/intelligence/IntelligenceDashboardPage')
);
const EvidenceExplorerPage = lazy(() => import('./pages/intelligence/EvidenceExplorerPage'));
const RecommendationDetailPage = lazy(
  () => import('./pages/intelligence/RecommendationDetailPage')
);
const AIAssistantPage = lazy(() => import('./pages/ai/AIAssistantPage'));
const ReportsPage = lazy(() => import('./pages/reports/ReportsPage'));
const ProjectWorkspace = lazy(() => import('./layouts/ProjectWorkspace'));

function App() {
  return (
    <Suspense fallback={<Loading />}>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="/projects" element={<DashboardPage />} />
          <Route path="/projects/new" element={<CreateProjectPage />} />
          <Route path="/projects/:id" element={<ProjectWorkspace />}>
            <Route index element={<ProjectOverviewPage />} />
            <Route path="knowledge" element={<KnowledgeBrowserPage />} />
            <Route path="knowledge/:kid" element={<KnowledgeDetailPage />} />
            <Route path="intelligence" element={<IntelligenceDashboardPage />} />
            <Route path="intelligence/:iid" element={<RecommendationDetailPage />} />
            <Route path="evidence" element={<EvidenceExplorerPage />} />
            <Route path="ai" element={<AIAssistantPage />} />
            <Route path="reports" element={<ReportsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </Suspense>
  );
}

export default App;
