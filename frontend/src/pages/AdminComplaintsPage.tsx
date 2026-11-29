import React, { useState, useEffect } from 'react';
import { 
  MessageSquareWarning, 
  Search, 
  CheckCircle2, 
  AlertCircle, 
  Clock, 
  X,
  FileText,
  Landmark,
  Building,
  AlertTriangle,
  Send,
  HelpCircle,
  ArrowUpRight,
  RefreshCw,
  Filter,
  User
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { 
  fetchAllGrievancesApi, 
  postGrievanceActionApi, 
  GrievanceItem 
} from '../services/api';

export const AdminComplaintsPage: React.FC = () => {
  const [complaints, setComplaints] = useState<GrievanceItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [bankFilter, setBankFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  
  const [selectedComplaint, setSelectedComplaint] = useState<GrievanceItem | null>(null);
  const [actionType, setActionType] = useState<'acknowledge' | 'request_info' | 'respond' | 'resolve' | 'escalate'>('acknowledge');
  const [actionNote, setActionNote] = useState('');
  const [escalateTo, setEscalateTo] = useState('District Lead Bank Manager (LDM Durg)');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToastMsg(msg);
    setTimeout(() => setToastMsg(null), 3500);
  };

  const loadComplaints = async () => {
    setIsLoading(true);
    try {
      const data = await fetchAllGrievancesApi({
        bank_name: bankFilter,
        status: statusFilter,
        search: searchQuery
      });
      setComplaints(data);
    } catch (err) {
      console.error('Failed to load grievances', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadComplaints();
  }, [bankFilter, statusFilter]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadComplaints();
  };

  const handleExecuteAction = async () => {
    if (!selectedComplaint) return;
    setIsSubmitting(true);
    try {
      const noteToSend = actionNote.trim() || (
        actionType === 'acknowledge' ? 'Grievance acknowledged by Bank Officer. Assigned for ledger and sanction verification.' :
        actionType === 'resolve' ? 'Issue resolved after branch audit and reconciliation.' :
        actionType === 'escalate' ? `Escalated to ${escalateTo}` : 'Officer reviewed the case.'
      );

      const updated = await postGrievanceActionApi(selectedComplaint.id, {
        action: actionType,
        actor_name: 'Vikas Sharma (SBI Patan Officer)',
        actor_role: 'bank',
        note: noteToSend,
        escalate_to: actionType === 'escalate' ? escalateTo : undefined
      });

      // Update in local list
      setComplaints(prev => prev.map(c => c.id === updated.id ? updated : c));
      setSelectedComplaint(updated);
      setActionNote('');
      showToast(`Action '${actionType}' completed successfully.`);
      setTimeout(() => setSelectedComplaint(null), 800);
    } catch (err) {
      console.error('Action failed', err);
      showToast('Action failed. Please retry.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const countPending = complaints.filter(c => ['Raised', 'Open', 'Under Investigation', 'Awaiting Farmer Info', 'In Progress'].includes(c.status)).length;
  const countResolved = complaints.filter(c => c.status === 'Resolved').length;

  return (
    <div className="space-y-6">
      {/* Toast Alert */}
      {toastMsg && (
        <div className="fixed top-20 right-6 z-50 px-4 py-2.5 rounded-xl bg-forest text-cream font-bold text-xs shadow-lg flex items-center gap-2 border border-emerald-400">
          <CheckCircle2 className="w-4 h-4 text-emerald-300" />
          <span>{toastMsg}</span>
        </div>
      )}

      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-warm-border pb-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-charcoal tracking-tight flex items-center gap-2">
            <MessageSquareWarning className="w-6 h-6 text-forest" />
            Bank Grievance & Inquiry Console
          </h1>
          <p className="text-xs sm:text-sm text-charcoal-muted mt-0.5">
            Real-time grievances routed to bank branches per RBI & Statutory Directives
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="px-3 py-1 rounded-xl bg-amber-50 border border-amber-300 text-xs font-bold text-amber-900">
            {countPending} Pending Review
          </div>
          <div className="px-3 py-1 rounded-xl bg-emerald-50 border border-emerald-300 text-xs font-bold text-emerald-900">
            {countResolved} Resolved
          </div>
          <button 
            onClick={loadComplaints}
            className="p-2 rounded-xl bg-cream-surface border border-warm-border hover:bg-tint text-charcoal transition-colors"
            title="Refresh Complaints"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-cream-surface p-4 rounded-2xl border border-warm-border shadow-soft flex flex-col md:flex-row md:items-center justify-between gap-3">
        {/* Bank Tabs */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold text-charcoal-muted flex items-center gap-1">
            <Landmark className="w-3.5 h-3.5 text-forest" />
            Bank Queue:
          </span>
          {[
            { id: 'All', label: 'All Banks' },
            { id: 'State Bank of India', label: 'State Bank of India' },
            { id: 'Chhattisgarh Rajya Gramin Bank', label: 'Gramin Bank' },
            { id: 'Durg District', label: 'Cooperative Bank' },
          ].map(b => (
            <button
              key={b.id}
              onClick={() => setBankFilter(b.id)}
              className={`px-3 py-1.5 rounded-xl font-bold text-xs transition-all ${
                bankFilter === b.id 
                  ? 'bg-forest text-cream shadow-sm' 
                  : 'bg-warm-bg text-charcoal hover:bg-tint border border-warm-border'
              }`}
            >
              {b.label}
            </button>
          ))}
        </div>

        {/* Status Dropdown & Search Form */}
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 bg-warm-bg rounded-xl border border-warm-border text-xs font-semibold text-charcoal shadow-sm focus:outline-none focus:ring-2 focus:ring-forest cursor-pointer"
          >
            <option value="All">All Statuses</option>
            <option value="Raised">Raised</option>
            <option value="Under Investigation">Under Investigation</option>
            <option value="Awaiting Farmer Info">Awaiting Farmer Info</option>
            <option value="In Progress">In Progress</option>
            <option value="Resolved">Resolved</option>
            <option value="Escalated">Escalated</option>
          </select>

          <form onSubmit={handleSearchSubmit} className="relative">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search ref, farmer, description..."
              className="pl-8 pr-3 py-2 bg-warm-bg rounded-xl border border-warm-border text-xs text-charcoal placeholder-charcoal-muted focus:outline-none focus:ring-2 focus:ring-forest w-48 sm:w-60"
            />
            <Search className="w-3.5 h-3.5 text-charcoal-muted absolute left-2.5 top-2.5" />
          </form>
        </div>
      </div>

      {/* Complaints List */}
      {isLoading ? (
        <div className="p-12 text-center text-xs text-charcoal-muted bg-cream-surface rounded-2xl border border-warm-border">
          <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-forest" />
          Loading grievances from bank queue...
        </div>
      ) : complaints.length === 0 ? (
        <div className="p-12 text-center text-xs text-charcoal-muted bg-cream-surface rounded-2xl border border-warm-border">
          <CheckCircle2 className="w-8 h-8 text-emerald-600 mx-auto mb-2" />
          No grievances found matching the current bank or status filter.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {complaints.map((item) => (
            <div
              key={item.id}
              className="bg-cream-surface rounded-2xl p-5 border border-warm-border shadow-card flex flex-col md:flex-row md:items-center justify-between gap-4 hover:border-forest/50 transition-all"
            >
              <div className="space-y-2 max-w-3xl">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-[10px] font-mono font-bold text-forest bg-tint px-2 py-0.5 rounded-md border border-forest/20">
                    {item.grievance_ref}
                  </span>
                  <span className="text-xs font-bold text-charcoal">
                    {item.farmer_name} ({item.farmer_id})
                  </span>
                  <span className="text-xs px-2 py-0.5 rounded-md bg-warm-bg text-charcoal-muted font-medium border border-warm-border">
                    {item.bank_name}
                  </span>
                  {item.record_ref && (
                    <span className="text-xs text-charcoal-muted">
                      • Ref: {item.record_ref}
                    </span>
                  )}
                  {item.difference_amount && item.difference_amount > 0 && (
                    <span className="text-xs font-extrabold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-md border border-amber-200">
                      Discrepancy: ₹{item.difference_amount.toLocaleString('en-IN')}
                    </span>
                  )}
                  <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                    item.status === 'Resolved' ? 'bg-emerald-100 text-emerald-800 border border-emerald-300' :
                    item.status === 'Escalated' ? 'bg-purple-100 text-purple-800 border border-purple-300' :
                    item.status === 'Awaiting Farmer Info' ? 'bg-blue-100 text-blue-800 border border-blue-300' :
                    'bg-amber-100 text-amber-900 border border-amber-300'
                  }`}>
                    {item.status}
                  </span>
                </div>

                <h3 className="text-sm sm:text-base font-bold text-charcoal">
                  {item.issue_type}
                </h3>

                <p className="text-xs text-charcoal leading-relaxed bg-warm-bg/70 p-3 rounded-xl border border-warm-border/80">
                  "{item.description}"
                </p>

                {item.timeline && item.timeline.length > 0 && (
                  <div className="space-y-1 pt-1">
                    <span className="text-[11px] font-bold text-charcoal-muted uppercase tracking-wider block">
                      Audit Trail & Actions ({item.timeline.length} events):
                    </span>
                    <div className="flex flex-col gap-1">
                      {item.timeline.slice(-2).map((ev, eIdx) => (
                        <div key={eIdx} className="text-[11px] text-charcoal-muted flex items-start gap-1.5">
                          <Clock className="w-3 h-3 text-forest flex-shrink-0 mt-0.5" />
                          <span>
                            <strong className="text-charcoal font-semibold">{ev.actor_name}</strong> ({ev.action}): {ev.note}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="flex flex-col sm:flex-row md:flex-col items-stretch sm:items-center md:items-end gap-2 shrink-0">
                <button
                  onClick={() => {
                    setSelectedComplaint(item);
                    setActionType(item.status === 'Raised' ? 'acknowledge' : 'respond');
                  }}
                  className="px-4 py-2.5 rounded-xl bg-forest hover:bg-forest-light text-cream text-xs font-bold shadow-soft transition-colors flex items-center justify-center gap-1.5"
                >
                  <Send className="w-3.5 h-3.5" />
                  <span>Review & Respond</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Review & Action Modal */}
      {selectedComplaint && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4">
          <div className="bg-cream-surface rounded-t-3xl sm:rounded-3xl max-w-xl w-full p-5 sm:p-6 shadow-2xl border border-warm-border space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between border-b border-warm-border pb-3">
              <div>
                <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-forest">
                  {selectedComplaint.grievance_ref}
                </span>
                <h3 className="text-base sm:text-lg font-bold text-charcoal">
                  {selectedComplaint.farmer_name} • {selectedComplaint.issue_type}
                </h3>
                <p className="text-xs text-charcoal-muted flex items-center gap-2 mt-0.5">
                  <span>Bank: {selectedComplaint.bank_name}</span>
                  {selectedComplaint.record_ref && <span>• Ref: {selectedComplaint.record_ref}</span>}
                  <span>• Status: <strong>{selectedComplaint.status}</strong></span>
                </p>
              </div>
              <button
                onClick={() => setSelectedComplaint(null)}
                className="w-8 h-8 rounded-full bg-warm-bg border border-warm-border flex items-center justify-center text-charcoal-muted hover:text-charcoal"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Farmer Statement */}
            <div className="p-3.5 rounded-xl bg-warm-bg border border-warm-border space-y-2 text-xs">
              <p className="font-bold text-charcoal">Farmer's Submission:</p>
              <p className="text-charcoal-muted leading-relaxed">"{selectedComplaint.description}"</p>
              {selectedComplaint.attachment_name && (
                <div className="flex items-center gap-1.5 text-forest font-semibold pt-1">
                  <FileText className="w-3.5 h-3.5" />
                  <span>Attached File: {selectedComplaint.attachment_name}</span>
                </div>
              )}
            </div>

            {/* Timeline */}
            {selectedComplaint.timeline && selectedComplaint.timeline.length > 0 && (
              <div className="p-3.5 rounded-xl bg-cream border border-warm-border space-y-2">
                <span className="text-xs font-bold text-charcoal block">Full Event Timeline</span>
                <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
                  {selectedComplaint.timeline.map((ev, idx) => (
                    <div key={idx} className="text-[11px] p-2 rounded-lg bg-warm-bg/70 border border-warm-border/60">
                      <div className="flex items-center justify-between font-semibold text-charcoal mb-0.5">
                        <span>{ev.actor_name} ({ev.actor_role})</span>
                        <span className="text-[10px] text-charcoal-muted">{ev.timestamp ? ev.timestamp.slice(0, 10) : ''}</span>
                      </div>
                      <p className="text-charcoal-muted">{ev.note}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Officer Action Selector */}
            <div className="space-y-2">
              <label className="block text-xs font-bold text-charcoal">Select Officer Action:</label>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-1.5">
                {[
                  { id: 'acknowledge', label: 'Acknowledge' },
                  { id: 'request_info', label: 'Request Docs' },
                  { id: 'respond', label: 'Reply' },
                  { id: 'resolve', label: 'Resolve' },
                  { id: 'escalate', label: 'Escalate' },
                ].map(act => (
                  <button
                    key={act.id}
                    onClick={() => setActionType(act.id as any)}
                    className={`py-1.5 px-2 rounded-lg text-xs font-bold border transition-colors ${
                      actionType === act.id 
                        ? 'bg-forest text-cream border-forest shadow-soft' 
                        : 'bg-warm-bg text-charcoal border-warm-border hover:bg-tint'
                    }`}
                  >
                    {act.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Note input */}
            <div>
              <label className="block text-xs font-bold text-charcoal mb-1">
                {actionType === 'acknowledge' ? 'Acknowledgment Note (Sent to Farmer):' :
                 actionType === 'request_info' ? 'Documents / Information Required from Farmer:' :
                 actionType === 'resolve' ? 'Official Resolution Summary (e.g. Ledger Credit / Fee Reversal):' :
                 actionType === 'escalate' ? 'Escalation Reason & Authority:' :
                 'Officer Response / Clarification:'}
              </label>
              <textarea
                rows={3}
                value={actionNote}
                onChange={(e) => setActionNote(e.target.value)}
                placeholder={
                  actionType === 'request_info' ? 'E.g., Please upload updated passbook page showing 20 Jan disbursement.' :
                  actionType === 'resolve' ? 'E.g., Administrative deduction of ₹5,000 reversed and credited to KCC account per RBI norms.' :
                  'Enter official notes...'
                }
                className="w-full p-3 bg-warm-bg border border-warm-border rounded-xl text-xs text-charcoal focus:outline-none focus:ring-2 focus:ring-forest placeholder-charcoal-muted"
              />
            </div>

            {actionType === 'escalate' && (
              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">Escalate To Authority:</label>
                <select
                  value={escalateTo}
                  onChange={(e) => setEscalateTo(e.target.value)}
                  className="w-full p-2.5 bg-warm-bg border border-warm-border rounded-xl text-xs text-charcoal focus:outline-none focus:ring-2 focus:ring-forest"
                >
                  <option value="District Lead Bank Manager (LDM Durg)">District Lead Bank Manager (LDM Durg)</option>
                  <option value="RBI Banking Ombudsman (Raipur)">RBI Banking Ombudsman (Raipur)</option>
                  <option value="District Food & Civil Supplies Controller">District Food & Civil Supplies Controller</option>
                  <option value="State PMFBY Grievance Redressal Committee">State PMFBY Grievance Redressal Committee</option>
                </select>
              </div>
            )}

            {/* Submit & Close Buttons */}
            <div className="flex items-center gap-2 pt-2">
              <button
                disabled={isSubmitting}
                onClick={handleExecuteAction}
                className="flex-1 h-12 rounded-xl bg-forest hover:bg-forest-light text-cream font-bold text-xs shadow-soft flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
              >
                {isSubmitting ? (
                  <RefreshCw className="w-4 h-4 animate-spin" />
                ) : (
                  <CheckCircle2 className="w-4 h-4" />
                )}
                <span>
                  {actionType === 'acknowledge' ? 'Acknowledge Case' :
                   actionType === 'request_info' ? 'Send Document Request to Farmer' :
                   actionType === 'resolve' ? 'Resolve Grievance & Close' :
                   actionType === 'escalate' ? 'Submit Escalation' : 'Submit Response'}
                </span>
              </button>
              <button
                onClick={() => setSelectedComplaint(null)}
                className="px-4 h-12 rounded-xl bg-warm-bg border border-warm-border text-charcoal font-semibold text-xs hover:bg-tint"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
