export default function GlassCard({ children, className = "", hover = false, ...props }) {
  return (
    <div
      className={`glass-panel rounded-2xl ${hover ? "glass-panel-hover" : ""} ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
