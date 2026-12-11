import axios from 'axios';

export type Department = 'Engineering' | 'HR' | 'Finance' | 'Operations';
export type UserRole = 'Employee' | 'Team Lead' | 'Admin';
export type PermissionScope = 'Public' | 'Department' | 'Admin';

export interface User {
  id: number;
  username: string;
  email: string;
  role: UserRole;
  department: Department;
  is_active: boolean;
  created_at: string;
}

export interface KnowledgeItem {
  id: number;
  title: string;
  type: string;
  file_path?: string | null;
  source_url?: string | null;
  department: string;
  tags?: string | null;
  owner_id?: number | null;
  version: string;
  status: string;
  permission: string;
  created_at: string;
}

export interface DocumentChunk {
  id: number;
  document_id: number;
  content: string;
  summary?: string | null;
  keywords?: string | null;
  topic?: string | null;
  named_entities?: string | null;
  faiss_id?: number | null;
  metadata_json?: string | null;
  created_at: string;
}

export interface GitRepository {
  id: number;
  name: string;
  clone_url: string;
  status: string;
  error_message?: string | null;
  last_synced?: string | null;
  owner_id?: number | null;
  created_at: string;
}

export interface GitTreeNode {
  name: string;
  path: string;
  type: 'directory' | 'file';
  children?: GitTreeNode[];
}

export interface GitFileContent {
  name: string;
  path: string;
  content: string;
}

export interface WikiSource {
  id: number;
  title: string;
  type: string;
  source_url: string;
  status: string;
  error_message?: string | null;
  last_synced?: string | null;
  owner_id?: number | null;
  created_at: string;
}

export interface Contribution {
  id: number;
  title: string;
  item_type: 'document' | 'repo' | 'wiki';
  source_url?: string | null;
  file_path?: string | null;
  department: string;
  tags?: string | null;
  permission: string;
  contributor_id: number;
  contributor_username?: string | null;
  status: string;
  comments?: string | null;
  reviewer_id?: number | null;
  reviewed_at?: string | null;
  created_at: string;
}

export interface Citation {
  chunk_id?: number;
  document_id: number;
  title: string;
  type: string;
  source_url?: string | null;
  file_path?: string | null;
  chunk_content: string;
  confidence: number;
}

export interface SearchResult {
  answer: string;
  confidence_score: number;
  citations: Citation[];
  related_questions: string[];
}

export interface FeedComment {
  id: number;
  post_id: number;
  user_id: number;
  username: string;
  content: string;
  created_at: string;
}

export interface FeedPost {
  id: number;
  title: string;
  content: string;
  type: string;
  author_id: number;
  author_username: string;
  upvotes: number;
  bookmarks: number;
  tags?: string | null;
  created_at: string;
  comments: FeedComment[];
  has_upvoted: boolean;
  has_bookmarked: boolean;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  title: string;
  message: string;
  type: string;
  is_read: boolean;
  created_at: string;
}

export interface AuditLog {
  id: number;
  user_id?: number | null;
  username?: string | null;
  action: string;
  target_type?: string | null;
  target_id?: number | null;
  details?: string | null;
  timestamp: string;
}

export interface DashboardActivity {
  id: number;
  username: string;
  action: string;
  type: 'doc' | 'git' | 'contrib' | 'wiki';
  description: string;
  timestamp: string;
}

export interface TrendingSearch {
  query: string;
  count: number;
}

export interface TrendingPostSummary {
  id: number;
  title: string;
  type: string;
  upvotes: number;
  author_username: string;
  comment_count: number;
  created_at: string;
}

export interface DashboardMetrics {
  total_docs: number;
  total_repos: number;
  total_wikis: number;
  total_users: number;
  today_searches: number;
  total_searches: number;
  activities: DashboardActivity[];
  trending: TrendingSearch[];
  trending_posts: TrendingPostSummary[];
}

export interface FailedQueryRecord {
  id: number;
  query: string;
  confidence_score: number;
  reason: string;
  timestamp: string;
}

export interface AnalyticsSummary {
  total_searches: number;
  failed_searches: number;
  failed_queries: FailedQueryRecord[];
  success_rate: number;
  average_response_time_ms: number;
  department_queries: { department: string; queries: number }[];
  popular_topics: { topic: string; count: number }[];
  faiss_total_vectors: number;
  total_document_chunks: number;
}

export interface SearchesOverTimePoint {
  date: string;
  searches: number;
}

export interface SystemStatus {
  embedding_model: string;
  embedding_mode: string;
  embedding_dimension: number;
  faiss_vectors: number;
  openai_configured: boolean;
  llm_model: string;
}

export function extractApiError(err: unknown, fallback: string): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string' && detail.trim()) {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0 && detail[0]?.msg) {
      return String(detail[0].msg);
    }
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return fallback;
}
