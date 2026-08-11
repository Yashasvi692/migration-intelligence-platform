import { useState } from 'react';

interface Comment {
  id: string;
  author: string;
  text: string;
  timestamp: string;
}

interface CommentsSectionProps {
  comments?: Comment[];
}

export function CommentsSection({ comments = [] }: CommentsSectionProps) {
  const [newComment, setNewComment] = useState('');

  const handleAdd = () => {
    if (!newComment.trim()) return;
    setNewComment('');
  };

  return (
    <section className="comments-section" aria-label="Comments">
      <h3>Comments ({comments.length})</h3>
      <ul className="comment-list">
        {comments.map((c) => (
          <li key={c.id} className="comment">
            <div className="comment-header">
              <strong>{c.author}</strong>
              <span>{c.timestamp}</span>
            </div>
            <p>{c.text}</p>
          </li>
        ))}
        {comments.length === 0 && <p className="empty-state">No comments yet.</p>}
      </ul>
      <div className="comment-input">
        <textarea
          value={newComment}
          onChange={(e) => setNewComment(e.target.value)}
          placeholder="Add a comment..."
          rows={2}
          aria-label="Add a comment"
        />
        <button className="btn btn-primary" onClick={handleAdd}>
          Post
        </button>
      </div>
    </section>
  );
}
