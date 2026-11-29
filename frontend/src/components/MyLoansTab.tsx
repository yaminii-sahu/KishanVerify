import React, { useState, useEffect } from 'react';
import { 
  CheckCircle2, 
  AlertCircle, 
  HelpCircle, 
  Landmark, 
  FileText, 
  Upload, 
  RefreshCw, 
  FileUp, 
  PlusCircle, 
  ArrowRight, 
  ShieldCheck, 
  Clock, 
  ChevronDown, 
  ChevronUp, 
  ExternalLink,
  Volume2,
  AlertTriangle,
  FolderLock
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import confetti from 'canvas-confetti';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import { fetchMyLoansApi, fetchLoanApplicationsApi, getOrCreateReportApi, reverifyLoanApi, MyLoanItem, LoanApplicationItem } from '../services/api';
import { AudioSummaryPlayer } from './AudioSummaryPlayer';
import { BasisOfCheckCard } from './BasisOfCheckCard';

interface MyLoansTabProps {
  onCheckNewLoan: () => void;
}

export const MyLoansTab: React.FC<MyLoansTabProps> = ({ onCheckNewLoan }) => {
  const { language } = useLanguage();
  const { farmer } = useAuth();
  const navigate = useNavigate();

  const [loans, setLoans] = useState<MyLoanItem[]>([]);
  const [applications, setApplications] = useState<LoanApplicationItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [expandedLoanId, setExpandedLoanId] = useState<number | null>(null);
  const [reverifyingLoanRef, setReverifyingLoanRef] = useState<string | null>(null);
  const [reverifyMessage, setReverifyMessage] = useState<string | null>(null);

  useEffect(() => {
    let isMounted = true;
    async function loadLoans() {
      setIsLoading(true);
      try {
        const res = await fetchMyLoansApi(farmer.farmerId);
        if (isMounted) {
          if (res?.loans) setLoans(res.loans);
          if (res?.applications && res.applications.length > 0) {
            setApplications(res.applications);
          } else {
            const apps = await fetchLoanApplicationsApi(farmer.farmerId);
            if (isMounted) setApplications(apps);
          }
        }
      } catch (err) {
        console.error('Failed to load my loans', err);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }
    loadLoans();
  }, [farmer.farmerId]);

  const handleReverify = async (loanRef: string) => {
    setReverifyingLoanRef(loanRef);
    setReverifyMessage(null);
    try {
      const updated = await reverifyLoanApi(loanRef);
      setLoans((prev) => prev.map((l) => (l.loan_ref === loanRef ? updated : l)));
      setReverifyMessage(
        language === 'hi'
          ? `ऋण ${loanRef} का सत्यापन पुनः पूर्ण हुआ: ${updated.verification_status}`
          : `Re-verification complete for ${loanRef}: ${updated.verification_status}`
      );
      if (updated.verification_status === 'Verified') {
        confetti({
          particleCount: 50,
          spread: 60,
          origin: { y: 0.6 },
          colors: ['#5B7A47', '#4A6538', '#E4EBD6'],
        });
      }
    } catch (err) {
      console.error('Re-verification failed', err);
    } finally {
      setReverifyingLoanRef(null);
    }
  };

  const filteredLoans = loans.filter((l) => {
    if (statusFilter === 'all') return true;
    return l.verification_status.toLowerCase() === statusFilter.toLowerCase();
  });

  const countVerified = loans.filter((l) => l.verification_status === 'Verified').length;
  const countNeedsReview = loans.filter((l) => l.verification_status === 'Needs Review').length;
  const countNotVerified = loans.filter((l) => l.verification_status === 'Not Verified').length;

  return (
    <div className="space-y-6">
      {/* Top Summary Strip and Action Button */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 p-4 rounded-xl bg-cream-surface border border-warm-border shadow-soft">
        <div>
          <h2 className="text-base font-bold text-charcoal">
            {language === 'hi' ? 'मेरे मौजूदा कृषि ऋण' : 'My Existing Agricultural Loans'}
          </h2>
          <p className="text-xs text-muted mt-0.5">
            {language === 'hi'
              ? 'आपके बैंक ऋणों की स्वीकृति, वास्तविक वितरण एवं ब्याज दरों का वैधानिक सत्यापन स्थिति।'
              : 'Status of your bank loan sanction limits, disbursed amounts, and statutory compliance.'}
          </p>
        </div>

        <button
          onClick={onCheckNewLoan}
          className="px-4 py-2.5 rounded-lg bg-forest text-cream font-bold text-xs hover:bg-forest-light transition-colors flex items-center justify-center gap-2 shadow-soft flex-shrink-0"
        >
          <PlusCircle className="w-4 h-4" />
          <span>{language === 'hi' ? 'नया ऋण जांचें / संस्वीकृति पत्र' : 'Check a New Loan / Upload'}</span>
        </button>
      </div>

      {/* Loan Applications Lifecycle & Status Tracker */}
      {applications.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-forest" />
              <h3 className="text-sm font-bold text-charcoal">
                {language === 'hi' ? 'ऋण आवेदन एवं संस्वीकृति स्थिति' : 'Active Loan Applications & Sanction Status'}
              </h3>
            </div>
            <span className="text-xs text-charcoal-muted">
              {applications.length} {language === 'hi' ? 'आवेदन ट्रैक किया जा रहा है' : 'application(s) tracked'}
            </span>
          </div>

          {applications.map((app) => {
            const isNotSanctioned = app.status.toLowerCase().includes('not sanctioned') || app.status.toLowerCase().includes('not_sanctioned');
            const completionPct = Math.round((app.provided_documents_count / Math.max(1, app.total_required_documents_count)) * 100);

            return (
              <div 
                key={app.id || app.application_ref}
                className="rounded-2xl bg-cream-surface border-2 border-amber-200/80 p-5 shadow-soft space-y-5"
              >
                {/* Header row */}
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-warm-border/60 pb-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-sm sm:text-base text-charcoal">
                        {language === 'hi' && app.product_name_hi ? app.product_name_hi : app.product_name}
                      </span>
                      <span className="text-xs px-2 py-0.5 rounded-full bg-warm-bg text-charcoal-muted font-mono font-medium border border-warm-border">
                        {app.application_ref}
                      </span>
                    </div>
                    <p className="text-xs text-charcoal-muted flex flex-wrap items-center gap-2">
                      <span className="font-medium text-charcoal">{app.bank_name}</span>
                      {app.branch_name && <span>• {app.branch_name}</span>}
                      {app.land_parcel_label && <span>• {app.land_parcel_label}</span>}
                      <span>• {language === 'hi' ? 'आवेदन तिथि:' : 'Applied:'} {app.applied_date}</span>
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-3">
                    <div className="text-right">
                      <span className="text-xs text-charcoal-muted block">{language === 'hi' ? 'मांगी गई राशि' : 'Requested Limit'}</span>
                      <span className="text-base font-extrabold text-forest">₹{app.requested_amount.toLocaleString('en-IN')}</span>
                    </div>
                    {isNotSanctioned ? (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-50 text-amber-900 border border-amber-300 font-bold text-xs shadow-sm">
                        <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
                        {language === 'hi' ? 'अभी स्वीकृत नहीं हुआ (समीक्षा अपेक्षित)' : 'Not Sanctioned Yet (May Need Review)'}
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-forest/10 text-forest border border-forest/30 font-bold text-xs">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        {app.status}
                      </span>
                    )}
                  </div>
                </div>

                {/* Lifecycle Progress Stepper */}
                <div className="bg-warm-bg/50 p-4 rounded-xl border border-warm-border/60">
                  <span className="text-xs font-bold text-charcoal-muted uppercase tracking-wider block mb-3">
                    {language === 'hi' ? 'आवेदन जीवन-चक्र चरण' : 'Application Lifecycle Stages'}
                  </span>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 relative">
                    {app.lifecycle_stages.map((stage, idx) => {
                      const isCompleted = stage.status === 'completed';
                      const isCurrent = stage.status === 'current';
                      const isFailed = stage.status === 'failed';

                      return (
                        <div 
                          key={idx} 
                          className={`p-3 rounded-xl border transition-all ${
                            isFailed 
                              ? 'bg-amber-50/80 border-amber-300' 
                              : isCompleted 
                              ? 'bg-emerald-50/70 border-emerald-300' 
                              : isCurrent 
                              ? 'bg-sky-50/80 border-sky-300 ring-2 ring-sky-200' 
                              : 'bg-warm-bg/60 border-warm-border opacity-70'
                          }`}
                        >
                          <div className="flex items-center justify-between mb-1.5">
                            <span className="text-[11px] font-mono font-bold text-charcoal-muted">
                              0{idx + 1}
                            </span>
                            {isCompleted && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                            {isCurrent && <Clock className="w-4 h-4 text-sky-600 animate-pulse" />}
                            {isFailed && <AlertTriangle className="w-4 h-4 text-amber-600" />}
                          </div>
                          <span className={`text-xs font-bold block ${
                            isFailed ? 'text-amber-900' : isCompleted ? 'text-emerald-900' : isCurrent ? 'text-sky-900' : 'text-charcoal-muted'
                          }`}>
                            {language === 'hi' && stage.stage_hi ? stage.stage_hi : stage.stage}
                          </span>
                          {stage.date && (
                            <span className="text-[10px] text-charcoal-muted font-medium block mt-0.5">
                              {stage.date}
                            </span>
                          )}
                          <span className="text-[11px] text-charcoal-muted line-clamp-2 mt-1">
                            {stage.description}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Why is it not sanctioned yet? Card */}
                {isNotSanctioned && (
                  <div className="space-y-4 rounded-xl bg-amber-50/60 border border-amber-200/90 p-4">
                    <div className="flex items-start gap-3">
                      <div className="p-2 rounded-lg bg-amber-100 text-amber-800 mt-0.5">
                        <AlertCircle className="w-5 h-5 text-amber-700" />
                      </div>
                      <div className="space-y-1">
                        <h4 className="text-xs sm:text-sm font-bold text-amber-950">
                          {language === 'hi' ? 'यह ऋण अभी स्वीकृत क्यों नहीं हुआ है?' : 'Why is this loan not sanctioned yet?'}
                        </h4>
                        <p className="text-xs text-amber-900/90 leading-relaxed">
                          {language === 'hi' 
                            ? 'आपके आवेदन में कुछ अनिवार्य दस्तावेज या पट्टा अभिलेख सत्यापन हेतु लंबित हैं। नीचे दी गई चेकलिस्ट के अनुसार दस्तावेज जमा कर आप बैंक समीक्षा पूर्ण करा सकते हैं।'
                            : 'This application has not been approved yet because certain mandatory documents or tenancy records are pending review. You can provide these to help the bank process your application.'}
                        </p>
                      </div>
                    </div>

                    {/* Progressive Checklist Meter */}
                    <div className="bg-cream-surface rounded-xl p-3 border border-amber-200">
                      <div className="flex items-center justify-between text-xs font-bold text-charcoal mb-1.5">
                        <span>
                          {language === 'hi' ? 'दस्तावेज एवं पात्रता चेकलिस्ट' : 'Document & Eligibility Checklist'}
                        </span>
                        <span className="text-forest font-extrabold">
                          {app.provided_documents_count} of {app.total_required_documents_count} {language === 'hi' ? 'उपलब्ध' : 'provided'} ({completionPct}%)
                        </span>
                      </div>
                      <div className="w-full bg-warm-bg rounded-full h-2.5 overflow-hidden">
                        <div 
                          className={`h-full transition-all duration-500 rounded-full ${
                            completionPct >= 100 ? 'bg-emerald-500' : completionPct >= 50 ? 'bg-amber-500' : 'bg-red-400'
                          }`}
                          style={{ width: `${completionPct}%` }}
                        />
                      </div>

                      {/* Checklist Items */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 mt-3">
                        {app.checklist.map((item, cIdx) => (
                          <div 
                            key={cIdx}
                            className={`p-2.5 rounded-lg border flex items-center justify-between gap-2 ${
                              item.is_provided
                                ? 'bg-emerald-50/50 border-emerald-200'
                                : item.status === 'expired'
                                ? 'bg-rose-50/60 border-rose-200'
                                : 'bg-amber-50/80 border-amber-200'
                            }`}
                          >
                            <div className="flex items-center gap-2 min-w-0">
                              {item.is_provided ? (
                                <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
                              ) : (
                                <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0" />
                              )}
                              <div className="min-w-0">
                                <span className="text-xs font-bold text-charcoal block truncate">
                                  {language === 'hi' && item.document_name_hi ? item.document_name_hi : item.document_name}
                                </span>
                                {item.upload_hint && (
                                  <span className="text-[10px] text-charcoal-muted block truncate">
                                    {item.upload_hint}
                                  </span>
                                )}
                              </div>
                            </div>

                            <div className="flex-shrink-0">
                              {item.is_provided ? (
                                <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-100/70 px-2 py-0.5 rounded-md">
                                  {language === 'hi' ? 'वॉल्ट में उपलब्ध' : 'In Vault'}
                                </span>
                              ) : (
                                <button
                                  onClick={() => navigate('/farmer/documents')}
                                  className="text-[11px] font-bold text-forest hover:text-forest-dark bg-white hover:bg-forest/10 px-2 py-1 rounded-md border border-forest/30 transition-colors"
                                >
                                  {language === 'hi' ? 'अपलोड करें' : 'Upload Now'}
                                </button>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Reasons list with Statutory citations */}
                    <div className="space-y-2">
                      <span className="text-[11px] font-bold text-charcoal-muted uppercase tracking-wider block">
                        {language === 'hi' ? 'समीक्षा बिंदु एवं वैधानिक स्रोत' : 'Review Points & Statutory Basis'}
                      </span>
                      {app.reasons.map((r, rIdx) => (
                        <div key={rIdx} className="p-2.5 rounded-lg bg-cream-surface border border-warm-border text-xs text-charcoal flex items-start gap-2">
                          <span className="text-amber-600 font-bold">•</span>
                          <span className="leading-relaxed">{r}</span>
                        </div>
                      ))}

                      {app.statutory_basis && app.statutory_basis.length > 0 && (
                        <div className="p-3 rounded-lg bg-cream-surface border border-warm-border text-xs text-charcoal space-y-1.5">
                          <span className="font-bold text-forest text-[11px] block">
                            {language === 'hi' ? 'जांच का वैधानिक आधार:' : 'Statutory Basis of this Check:'}
                          </span>
                          {app.statutory_basis.map((sb, sIdx) => (
                            <p key={sIdx} className="text-[11px] text-charcoal-muted leading-relaxed">
                              <strong>{sb.title}</strong>: {sb.rule}
                            </p>
                          ))}
                        </div>
                      )}
                    </div>

                    {/* Action buttons */}
                    <div className="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-amber-200/80">
                      <button
                        onClick={() => navigate('/farmer/profile')}
                        className="px-3 py-1.5 rounded-lg bg-white hover:bg-tint text-charcoal font-semibold text-xs border border-warm-border transition-colors"
                      >
                        {language === 'hi' ? 'भूमि / पट्टा विवरण अपडेट करें' : 'Update Land / Lease in Profile'}
                      </button>
                      <button
                        onClick={() => navigate('/farmer/documents')}
                        className="px-3 py-1.5 rounded-lg bg-forest hover:bg-forest-light text-cream font-bold text-xs shadow-soft transition-colors flex items-center gap-1.5"
                      >
                        <Upload className="w-3.5 h-3.5" />
                        {language === 'hi' ? 'दस्तावेज वॉल्ट में अपलोड करें' : 'Upload Documents to Vault'}
                      </button>
                      <button
                        onClick={() => navigate(`/farmer/grievance?ref=${app.application_ref}&type=loan`)}
                        className="px-3 py-1.5 rounded-lg bg-amber-100 hover:bg-amber-200 text-amber-900 font-bold text-xs border border-amber-300 transition-colors"
                      >
                        {language === 'hi' ? 'शाखा प्रबंधक से शिकायत / पूछताछ करें' : 'Raise Query to Bank'}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Filter and Count Pills */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-warm-bg/50 p-3 rounded-xl border border-warm-border/60 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold text-muted">{language === 'hi' ? 'स्थिति फ़िल्टर:' : 'Filter Status:'}</span>
          {[
            { id: 'all', label: language === 'hi' ? `सभी (${loans.length})` : `All (${loans.length})` },
            { id: 'Verified', label: language === 'hi' ? `सत्यापित (${countVerified})` : `Verified (${countVerified})` },
            { id: 'Needs Review', label: language === 'hi' ? `समीक्षा अपेक्षित (${countNeedsReview})` : `Needs Review (${countNeedsReview})` },
            { id: 'Not Verified', label: language === 'hi' ? `सत्यापित नहीं (${countNotVerified})` : `Not Verified (${countNotVerified})` },
          ].map((pill) => (
            <button
              key={pill.id}
              onClick={() => setStatusFilter(pill.id)}
              className={`px-3 py-1.5 rounded-lg font-semibold transition-colors ${
                statusFilter === pill.id
                  ? 'bg-forest text-cream shadow-soft'
                  : 'bg-cream-surface text-charcoal hover:bg-tint border border-warm-border'
              }`}
            >
              {pill.label}
            </button>
          ))}
        </div>

        {reverifyMessage && (
          <span className="text-xs font-semibold text-forest bg-forest/10 px-3 py-1 rounded-md border border-forest/20">
            {reverifyMessage}
          </span>
        )}
      </div>

      {/* Loans List */}
      {isLoading ? (
        <div className="py-16 text-center text-muted">
          <div className="animate-spin w-8 h-8 border-2 border-forest border-t-transparent rounded-full mx-auto mb-3" />
          <p className="text-sm">{language === 'hi' ? 'ऋण अभिलेख लोड हो रहे हैं...' : 'Loading loan records...'}</p>
        </div>
      ) : filteredLoans.length === 0 ? (
        <div className="p-8 text-center bg-cream-surface rounded-xl border border-warm-border text-muted">
          <p className="text-sm font-semibold">
            {language === 'hi' ? 'इस फ़िल्टर में कोई ऋण अभिलेख नहीं है।' : 'No loan records found in this category.'}
          </p>
          <button 
            onClick={() => setStatusFilter('all')} 
            className="mt-2 text-xs text-forest hover:underline font-semibold"
          >
            {language === 'hi' ? 'सभी देखें' : 'View all'}
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredLoans.map((loan) => {
            const isExpanded = expandedLoanId === loan.id;
            const isVerified = loan.verification_status === 'Verified';
            const isNeedsReview = loan.verification_status === 'Needs Review';
            const isNotVerified = loan.verification_status === 'Not Verified';

            return (
              <div 
                key={loan.id}
                className="bg-cream-surface rounded-xl border border-warm-border hover:border-forest/40 transition-all shadow-soft overflow-hidden"
              >
                {/* Header bar */}
                <div className="p-4 sm:p-5 border-b border-warm-border/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-xl bg-forest/10 border border-forest/20 flex items-center justify-center text-forest flex-shrink-0">
                      <Landmark className="w-5 h-5" />
                    </div>
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-extrabold text-charcoal text-base">
                          {loan.bank_name}
                        </span>
                        <span className="text-xs font-bold px-2 py-0.5 rounded bg-warm-bg text-muted border border-warm-border">
                          {loan.loan_ref}
                        </span>
                        <span className="text-xs font-semibold px-2 py-0.5 rounded bg-forest/10 text-forest">
                          {loan.loan_type}
                        </span>
                      </div>
                      <p className="text-xs text-muted mt-0.5 flex items-center gap-3">
                        <span>{language === 'hi' ? 'ऋण तिथि:' : 'Loan Date:'} {loan.loan_date}</span>
                        {loan.last_verified_at && (
                          <span>• {language === 'hi' ? 'अंतिम सत्यापन:' : 'Verified on:'} {loan.last_verified_at}</span>
                        )}
                        {loan.sanction_doc_name && (
                          <span className="hidden sm:inline">• {loan.sanction_doc_name}</span>
                        )}
                      </p>
                    </div>
                  </div>

                  {/* Status Badge */}
                  <div>
                    {isVerified && (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold bg-forest-bg text-forest border border-forest/30 shadow-soft">
                        <CheckCircle2 className="w-4 h-4" />
                        <span>{language === 'hi' ? 'सत्यापित' : 'Verified'}</span>
                      </span>
                    )}
                    {isNeedsReview && (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold bg-amber-50 text-amber-800 border border-amber-300 shadow-soft">
                        <AlertCircle className="w-4 h-4" />
                        <span>{language === 'hi' ? 'समीक्षा अपेक्षित' : 'Needs Review'}</span>
                      </span>
                    )}
                    {isNotVerified && (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold bg-stone-100 text-stone-700 border border-stone-300 shadow-soft">
                        <HelpCircle className="w-4 h-4" />
                        <span>{language === 'hi' ? 'सत्यापित नहीं' : 'Not Verified'}</span>
                      </span>
                    )}
                  </div>
                </div>

                {/* Arithmetic Breakdown strip */}
                <div className="p-4 sm:p-5 grid grid-cols-2 sm:grid-cols-4 gap-3 bg-warm-bg/25 border-b border-warm-border/60 text-xs">
                  <div>
                    <span className="text-muted block text-[11px] font-medium">
                      {language === 'hi' ? 'स्वीकृत राशि' : 'Approved Amount'}
                    </span>
                    <span className="text-sm font-bold text-charcoal block mt-0.5">
                      ₹{loan.approved_amount.toLocaleString()}
                    </span>
                  </div>

                  <div>
                    <span className="text-muted block text-[11px] font-medium">
                      {language === 'hi' ? 'वितरित राशि' : 'Disbursed Amount'}
                    </span>
                    <span className="text-sm font-bold text-charcoal block mt-0.5">
                      ₹{loan.disbursed_amount.toLocaleString()}
                    </span>
                  </div>

                  <div>
                    <span className="text-muted block text-[11px] font-medium">
                      {language === 'hi' ? 'अंतर (Difference)' : 'Difference'}
                    </span>
                    <span className={`text-sm font-extrabold block mt-0.5 ${
                      loan.difference > 0 ? 'text-amber-700' : 'text-forest'
                    }`}>
                      {loan.difference > 0 ? `₹${loan.difference.toLocaleString()}` : '₹0'}
                    </span>
                  </div>

                  <div>
                    <span className="text-muted block text-[11px] font-medium">
                      {language === 'hi' ? 'ब्याज दर' : 'Interest Rate'}
                    </span>
                    <span className="text-sm font-bold text-charcoal block mt-0.5">
                      {loan.interest_rate}% p.a.
                    </span>
                  </div>
                </div>

                {/* Reason Block (for Needs Review or Not Verified) */}
                {!isVerified && (
                  <div className="p-4 sm:p-5 bg-amber-50/40 border-b border-warm-border/60 space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 font-bold text-xs text-amber-950">
                        <AlertTriangle className="w-4 h-4 text-amber-700" />
                        <span>
                          {language === 'hi'
                            ? 'कारण विवरण एवं अनुशंसित कदम (समीक्षा अपेक्षित):'
                            : 'Reason Details & Recommended Steps:'}
                        </span>
                      </div>
                      
                      {/* Reason Codes */}
                      <div className="flex items-center gap-1.5 flex-wrap">
                        {loan.reason_codes.map((code, idx) => (
                          <span key={idx} className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-amber-100 text-amber-900 border border-amber-300">
                            {code}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Explanatory Reasons List */}
                    <ul className="space-y-1.5 text-xs text-amber-950 pl-5 list-disc">
                      {loan.reasons.map((r, i) => (
                        <li key={i} className="leading-relaxed font-medium">
                          {r}
                        </li>
                      ))}
                    </ul>

                    {/* Non-accusatory neutral note */}
                    <p className="text-[11px] text-muted italic">
                      {language === 'hi'
                        ? 'नोट: यह अंतर किसी अनधिकृत कार्य का प्रमाण नहीं है। यह बैंक प्रोसेसिंग शुल्क, बीमा प्रीमियम स्वतः कटौती या संस्वीकृति पत्र के अभाव के कारण हो सकता है।'
                        : 'Note: A discrepancy is not proof of wrongdoing. It may be due to valid processing deductions, insurance premium withholding, or pending document verification.'}
                    </p>
                  </div>
                )}

                {/* Audio player strip for this loan */}
                <div className="px-4 py-2.5 bg-cream-surface border-b border-warm-border/60">
                  <AudioSummaryPlayer
                    checkType="loan"
                    approvedAmount={loan.approved_amount}
                    disbursedAmount={loan.disbursed_amount}
                    difference={loan.difference}
                    bankName={loan.bank_name}
                  />
                </div>

                {/* Basis of Check Expandable Card */}
                {isExpanded && loan.basis_of_check && loan.basis_of_check.length > 0 && (
                  <div className="p-4 sm:p-5 bg-warm-bg/20 border-b border-warm-border/60">
                    <BasisOfCheckCard
                      checkType="loan"
                      isFlagged={loan.difference > 0}
                      sources={loan.basis_of_check.map((b) => ({
                        rule_code: b.rule_code,
                        scheme_name: b.scheme_name,
                        rule_type: b.rule_type,
                        title: b.scheme_name,
                        source_name: b.source_name,
                        source_document: b.source_document,
                        source_url: b.source_url,
                        authority: b.source_name,
                        document: b.source_document,
                        url: b.source_url,
                        effective_from: b.effective_from || '2024-04-01',
                        last_verified_on: b.last_verified_on || '2025-04-10',
                        status: b.status || 'verified',
                        data_origin: 'official',
                        details: b.details || b.description_en,
                        details_hi: b.details_hi || b.description_hi,
                        formula_or_value: b.formula_or_value,
                      }))}
                    />
                  </div>
                )}

                {/* Card Action Buttons */}
                <div className="p-3 sm:p-4 bg-cream-surface flex flex-wrap items-center justify-between gap-2.5">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleReverify(loan.loan_ref)}
                      disabled={reverifyingLoanRef === loan.loan_ref}
                      className="px-3.5 py-1.5 rounded-lg bg-forest/10 hover:bg-forest/20 text-forest font-bold text-xs flex items-center gap-1.5 transition-colors border border-forest/20 disabled:opacity-50"
                    >
                      <RefreshCw className={`w-3.5 h-3.5 ${reverifyingLoanRef === loan.loan_ref ? 'animate-spin' : ''}`} />
                      <span>{language === 'hi' ? 'पुनः सत्यापित करें' : 'Verify Now'}</span>
                    </button>

                    <button
                      onClick={async () => {
                        try {
                          const res = await getOrCreateReportApi({ record_type: 'loan', record_ref: loan.loan_ref, farmer_id: farmer.farmerId });
                          navigate(`/farmer/reports/${res.report_ref}`);
                        } catch {
                          navigate('/farmer/reports/REP-LN-2025-01');
                        }
                      }}
                      className="px-3 py-1.5 rounded-lg bg-warm-bg hover:bg-tint text-charcoal font-semibold text-xs border border-warm-border flex items-center gap-1.5 transition-colors"
                    >
                      <FileText className="w-3.5 h-3.5 text-muted" />
                      <span>{language === 'hi' ? 'विस्तृत रिपोर्ट' : 'View Report'}</span>
                    </button>

                    {!loan.sanction_doc_name && (
                      <button
                        onClick={() => navigate('/farmer/documents')}
                        className="px-3 py-1.5 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-900 font-semibold text-xs border border-amber-300 flex items-center gap-1.5 transition-colors"
                      >
                        <Upload className="w-3.5 h-3.5 text-amber-700" />
                        <span>{language === 'hi' ? 'संस्वीकृति पत्र अपलोड करें' : 'Upload Sanction Letter'}</span>
                      </button>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => navigate(`/farmer/grievances?record_ref=${loan.loan_ref}`)}
                      className="px-3 py-1.5 rounded-lg text-xs font-semibold text-muted hover:text-charcoal hover:bg-tint border border-warm-border/70"
                    >
                      {language === 'hi' ? 'शिकायत दर्ज करें' : 'Raise Grievance'}
                    </button>

                    <button
                      onClick={() => setExpandedLoanId(isExpanded ? null : loan.id)}
                      className="px-2.5 py-1.5 text-xs font-semibold text-forest hover:underline flex items-center gap-1"
                    >
                      <span>{isExpanded ? (language === 'hi' ? 'नियम छुपाएं' : 'Hide Rules') : (language === 'hi' ? 'जांच नियम देखें' : 'Basis of Check')}</span>
                      {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
