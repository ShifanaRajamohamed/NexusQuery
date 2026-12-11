import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowUp,
  Bookmark,
  HelpCircle,
  Megaphone,
  MessageSquare,
  Rss,
  Send,
  Tag,
  TrendingUp,
  User as UserIcon,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { type FeedComment, type FeedPost, extractApiError } from '../types/api';

interface FeedProps {
  forceTrending?: boolean;
  forceBookmarks?: boolean;
}

export const Feed: React.FC<FeedProps> = ({ forceTrending = false, forceBookmarks = false }) => {
  const { api } = useAuth();

  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [type, setType] = useState<'Post' | 'Announcement' | 'Question'>('Post');
  const [postTags, setPostTags] = useState('');
  const [submitLoading, setSubmitLoading] = useState(false);

  const [activeCommentPost, setActiveCommentPost] = useState<number | null>(null);
  const [commentInput, setCommentInput] = useState('');

  const fetchPosts = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await api.get<FeedPost[]>('/api/feed/posts');
      let data = [...res.data];

      if (forceTrending) {
        data.sort((a, b) => b.upvotes - a.upvotes);
      } else if (forceBookmarks) {
        data = data.filter((p) => p.has_bookmarked);
      }

      setPosts(data);
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to load feed posts'));
    } finally {
      setLoading(false);
    }
  }, [api, forceTrending, forceBookmarks]);

  useEffect(() => {
    fetchPosts();
  }, [fetchPosts]);

  const handleCreatePost = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    setSubmitLoading(true);
    setErrorMsg(null);
    try {
      await api.post('/api/feed/post', {
        title: title.trim(),
        content: content.trim(),
        type,
        tags: postTags.trim() || undefined,
      });
      setTitle('');
      setContent('');
      setPostTags('');
      fetchPosts();
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to publish post'));
    } finally {
      setSubmitLoading(false);
    }
  };

  const handleVote = async (postId: number, voteType: 'upvote' | 'downvote') => {
    try {
      const res = await api.post<{ upvotes: number; has_upvoted: boolean }>(
        `/api/feed/posts/${postId}/vote`,
        null,
        { params: { vote_type: voteType } }
      );
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? { ...p, upvotes: res.data.upvotes, has_upvoted: res.data.has_upvoted }
            : p
        )
      );
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to record vote'));
    }
  };

  const handleBookmarkToggle = async (postId: number) => {
    try {
      const res = await api.post<{ bookmarks: number; has_bookmarked: boolean }>(
        `/api/feed/posts/${postId}/bookmark`
      );
      setPosts((prev) => {
        const updated = prev.map((p) =>
          p.id === postId
            ? { ...p, bookmarks: res.data.bookmarks, has_bookmarked: res.data.has_bookmarked }
            : p
        );
        return forceBookmarks ? updated.filter((p) => p.has_bookmarked) : updated;
      });
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to toggle bookmark'));
    }
  };

  const handleCommentSubmit = async (e: React.FormEvent, postId: number) => {
    e.preventDefault();
    if (!commentInput.trim()) return;

    try {
      const res = await api.post<FeedComment>(`/api/feed/posts/${postId}/comment`, {
        content: commentInput.trim(),
      });
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId ? { ...p, comments: [...p.comments, res.data] } : p
        )
      );
      setCommentInput('');
    } catch (err) {
      setErrorMsg(extractApiError(err, 'Failed to add comment'));
    }
  };

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h2 className="text-xl font-extrabold text-white tracking-tight flex items-center gap-2">
          {forceTrending ? (
            <TrendingUp className="w-5 h-5 text-brand-success" />
          ) : forceBookmarks ? (
            <Bookmark className="w-5 h-5 text-brand-accent" />
          ) : (
            <Rss className="w-5 h-5 text-brand-primary" />
          )}
          {forceTrending
            ? 'Trending Knowledge Board'
            : forceBookmarks
            ? 'My Bookmarked Knowledge'
            : 'Collaborative Enterprise Feed'}
        </h2>
        <p className="text-slate-400 text-xs mt-1">
          {forceTrending
            ? 'Top-rated employee posts and announcements sorted by upvotes.'
            : forceBookmarks
            ? 'Posts and announcements saved to your personal bookmarks.'
            : 'Share announcements, ask organizational questions, and collaborate.'}
        </p>
      </div>

      {errorMsg && (
        <div className="p-3 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs flex gap-2 items-center">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className={`${!forceTrending && !forceBookmarks ? 'lg:col-span-2' : 'lg:col-span-3'} space-y-6`}>
          {loading ? (
            <div className="flex flex-col items-center justify-center py-20 text-slate-500 gap-2">
              <div className="w-6 h-6 border-2 border-brand-primary border-t-transparent rounded-full animate-spin" />
              <p className="text-xs">Loading feed...</p>
            </div>
          ) : posts.length === 0 ? (
            <div className="text-center py-20 text-slate-500 border border-bg-border rounded-xl bg-bg-card text-xs">
              {forceBookmarks
                ? 'You have not bookmarked any posts yet.'
                : 'No feed posts available yet.'}
            </div>
          ) : (
            posts.map((post) => (
              <div
                key={post.id}
                className="bg-bg-card border border-bg-border rounded-xl p-5 space-y-4 hover:border-slate-700 transition-all select-text"
              >
                <div className="flex justify-between items-start text-xs text-slate-400">
                  <div className="flex items-center gap-2">
                    <div className="w-6 h-6 rounded-full bg-brand-primary/10 border border-brand-primary/30 flex items-center justify-center text-brand-primary font-bold text-[10px]">
                      {post.author_username ? post.author_username[0].toUpperCase() : 'U'}
                    </div>
                    <span className="font-bold text-slate-300">{post.author_username}</span>
                    <span>•</span>
                    <span className="text-slate-500">
                      {new Date(post.created_at).toLocaleDateString()}
                    </span>
                  </div>

                  <span
                    className={`px-2 py-0.5 rounded text-[8px] font-extrabold uppercase flex items-center gap-1 ${
                      post.type === 'Announcement'
                        ? 'bg-brand-primary/10 text-brand-primary border border-brand-primary/20'
                        : post.type === 'Question'
                        ? 'bg-brand-warning/10 text-brand-warning border border-brand-warning/20'
                        : 'bg-bg-hover text-slate-400 border border-bg-border'
                    }`}
                  >
                    {post.type === 'Announcement' && <Megaphone className="w-2.5 h-2.5" />}
                    {post.type === 'Question' && <HelpCircle className="w-2.5 h-2.5" />}
                    {post.type}
                  </span>
                </div>

                <div className="space-y-2">
                  <h3 className="font-extrabold text-white text-base leading-tight">{post.title}</h3>
                  <p className="text-slate-300 text-xs leading-relaxed whitespace-pre-wrap">
                    {post.content}
                  </p>
                </div>

                {post.tags && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {post.tags.split(',').map((tag, ti) => (
                      <span
                        key={ti}
                        className="px-2 py-0.5 bg-bg-hover text-slate-400 rounded-full text-[10px] flex items-center gap-1"
                      >
                        <Tag className="w-2.5 h-2.5 text-slate-500" />
                        {tag.trim()}
                      </span>
                    ))}
                  </div>
                )}

                <div className="flex items-center gap-6 border-t border-bg-border/60 pt-3.5 text-xs text-slate-400">
                  <button
                    type="button"
                    onClick={() => handleVote(post.id, 'upvote')}
                    className={`flex items-center gap-1.5 hover:text-brand-success transition-colors ${
                      post.has_upvoted ? 'text-brand-success font-bold' : ''
                    }`}
                  >
                    <ArrowUp className="w-4 h-4" />
                    <span>Upvote ({post.upvotes})</span>
                  </button>

                  <button
                    type="button"
                    onClick={() =>
                      setActiveCommentPost(activeCommentPost === post.id ? null : post.id)
                    }
                    className={`flex items-center gap-1.5 hover:text-white transition-colors ${
                      activeCommentPost === post.id ? 'text-brand-primary font-bold' : ''
                    }`}
                  >
                    <MessageSquare className="w-4 h-4" />
                    <span>Comment ({post.comments.length})</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleBookmarkToggle(post.id)}
                    className={`flex items-center gap-1.5 hover:text-brand-accent transition-colors ml-auto ${
                      post.has_bookmarked ? 'text-brand-accent font-bold' : ''
                    }`}
                  >
                    <Bookmark
                      className={`w-4 h-4 ${
                        post.has_bookmarked ? 'fill-brand-accent text-brand-accent' : ''
                      }`}
                    />
                    <span>
                      {post.has_bookmarked ? 'Bookmarked' : 'Bookmark'} ({post.bookmarks})
                    </span>
                  </button>
                </div>

                {activeCommentPost === post.id && (
                  <div className="mt-4 border-t border-bg-border/40 pt-4 space-y-4">
                    <form
                      onSubmit={(e) => handleCommentSubmit(e, post.id)}
                      className="flex gap-2 text-xs"
                    >
                      <input
                        type="text"
                        required
                        placeholder="Write a response..."
                        value={commentInput}
                        onChange={(e) => setCommentInput(e.target.value)}
                        className="flex-1 bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-1.5 px-3 rounded-lg text-slate-200"
                      />
                      <button
                        type="submit"
                        className="p-2 bg-brand-primary hover:bg-brand-primaryHover text-white rounded-lg transition-colors"
                      >
                        <Send className="w-3.5 h-3.5" />
                      </button>
                    </form>

                    {post.comments.length > 0 && (
                      <div className="space-y-3 pl-3 border-l border-bg-border">
                        {post.comments.map((comment) => (
                          <div key={comment.id} className="text-xs space-y-1 bg-bg-hover/20 p-2.5 rounded-lg">
                            <div className="flex justify-between text-[10px] text-slate-500 font-semibold">
                              <span className="text-slate-300 font-bold flex items-center gap-1">
                                <UserIcon className="w-2.5 h-2.5 text-slate-500" /> {comment.username}
                              </span>
                              <span>{new Date(comment.created_at).toLocaleDateString()}</span>
                            </div>
                            <p className="text-slate-300">{comment.content}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))
          )}
        </div>

        {!forceTrending && !forceBookmarks && (
          <div className="lg:col-span-1 bg-bg-card border border-bg-border rounded-xl p-5 space-y-4 h-fit">
            <h3 className="font-bold text-white text-xs border-b border-bg-border pb-3 flex items-center gap-2">
              <Megaphone className="w-4 h-4 text-brand-primary" />
              Publish to Feed
            </h3>

            <form onSubmit={handleCreatePost} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-400 font-semibold mb-1">Post Title</label>
                <input
                  type="text"
                  required
                  placeholder="Ask a question or post an update..."
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600"
                />
              </div>

              <div>
                <label className="block text-slate-400 font-semibold mb-1">Scope Category</label>
                <select
                  value={type}
                  onChange={(e) =>
                    setType(e.target.value as 'Post' | 'Announcement' | 'Question')
                  }
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-2.5 rounded-lg text-slate-200"
                >
                  <option value="Post">Standard Post</option>
                  <option value="Announcement">Official Announcement</option>
                  <option value="Question">Question</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-400 font-semibold mb-1">Content</label>
                <textarea
                  required
                  placeholder="Share knowledge, architecture notes, or questions..."
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600 h-28 resize-none"
                />
              </div>

              <div>
                <label className="block text-slate-400 font-semibold mb-1">
                  Topics / Tags (comma-separated)
                </label>
                <input
                  type="text"
                  placeholder="deployment, oauth, leave"
                  value={postTags}
                  onChange={(e) => setPostTags(e.target.value)}
                  className="w-full bg-bg-hover border border-bg-border focus:border-brand-primary outline-none py-2 px-3 rounded-lg text-slate-200 placeholder-slate-600"
                />
              </div>

              <button
                type="submit"
                disabled={submitLoading || !title.trim() || !content.trim()}
                className="w-full py-2 bg-brand-primary hover:bg-brand-primaryHover disabled:bg-brand-primary/50 text-white font-bold rounded-xl transition-colors"
              >
                {submitLoading ? 'Publishing Post...' : 'Publish to Feed'}
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
};
