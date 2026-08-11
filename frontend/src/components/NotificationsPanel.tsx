interface Notification {
  id: string;
  type: 'info' | 'success' | 'warning' | 'error';
  message: string;
  timestamp: string;
}

interface NotificationsPanelProps {
  notifications?: Notification[];
}

const defaultNotifications: Notification[] = [
  { id: '1', type: 'success', message: 'Context analysis completed', timestamp: '2 min ago' },
  { id: '2', type: 'info', message: 'Knowledge lookup in progress', timestamp: '5 min ago' },
  {
    id: '3',
    type: 'warning',
    message: 'Review pending: Architecture Review',
    timestamp: '1 hour ago',
  },
];

export function NotificationsPanel({
  notifications = defaultNotifications,
}: NotificationsPanelProps) {
  return (
    <section className="notifications-panel" aria-label="Notifications">
      <h3>Notifications</h3>
      <ul className="notification-list" aria-live="polite">
        {notifications.map((n) => (
          <li key={n.id} className={`notification notification-${n.type}`}>
            <div className="notification-icon" aria-hidden="true">
              {n.type === 'success'
                ? '\u2713'
                : n.type === 'warning'
                ? '\u26A0'
                : n.type === 'error'
                ? '\u2717'
                : '\u2139'}
            </div>
            <div className="notification-content">
              <p>{n.message}</p>
              <span className="notification-time">{n.timestamp}</span>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
