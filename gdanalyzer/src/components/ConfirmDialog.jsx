import React from 'react';
import Modal from './Modal';

export default function ConfirmDialog({ open, title, message, confirmLabel = 'Delete', busy, onConfirm, onCancel }) {
  return (
    <Modal isOpen={open} onClose={onCancel} title={title} maxWidth="440px"
      footer={<>
        <button className="rs-btn" onClick={onCancel} disabled={busy}>Cancel</button>
        <button className="rs-btn rs-btn--primary" style={{ background: '#E5484D' }} onClick={onConfirm} disabled={busy}>{busy ? 'Working…' : confirmLabel}</button>
      </>}>
      <p className="rs-sub-h">{message}</p>
    </Modal>
  );
}
