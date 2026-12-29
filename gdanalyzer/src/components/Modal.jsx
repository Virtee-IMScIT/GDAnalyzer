import React, { useEffect } from 'react';
import { X } from 'lucide-react';

export default function Modal({ isOpen, onClose, title, children, footer, maxWidth = '560px' }) {
  useEffect(() => {
    if (!isOpen) return undefined;
    const onKey = (e) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);
  if (!isOpen) return null;
  return (
    <div className="rs-modal-back" onMouseDown={onClose}>
      <div className="rs-card rs-modal" role="dialog" aria-modal="true" aria-label={title} style={{ maxWidth }} onMouseDown={e => e.stopPropagation()}>
        <div className="rs-modal-head"><h3>{title}</h3><button className="rs-icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button></div>
        <div>{children}</div>
        {footer && <div className="rs-modal-foot">{footer}</div>}
      </div>
    </div>
  );
}
