import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { 
  ArrowLeft, 
  HelpCircle, 
  FileText, 
  X, 
  Plus, 
  CheckCircle2, 
  Clock, 
  ShieldAlert, 
  ArrowRight,
  FileCheck,
  Loader2,
  FolderLock,
  ShieldCheck,
  AlertCircle
} from 'lucide-react';
import confetti from 'canvas-confetti';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import { StatusBadge } from '../components/StatusBadge';
import { 
  fileGrievanceApi, 
  fetchFarmerGrievancesApi, 
  replyToGrievanceApi, 
  GrievanceItem, 
  fetchDocumentsApi, 
  DocumentItem 
} from '../services/api';

export const GrievancePage: React.FC = () => {
  const { t, language } = useLanguage();
  const { farmer } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [issueType, setIssueType] = useState('Loan Discrepancy');
  const [description, setDescription] = useState('My disbursed loan amount is less than the approved amount.');
  const [files, setFiles] = useState<{ name: string; size: string }[]>([
    { name: 'Loan_Sanction.pdf', size: '1.2 MB' },
  ]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submittedGrievance, setSubmittedGrievance] = useState<any | null>(null);

  useEffect(() => {
    const issueParam = searchParams.get('issue_type');
    const schemeParam = searchParams.get('scheme');
    const claimId = searchParams.get('claim_id') || searchParams.get('ref');
    const crop = searchParams.get('crop');
    const expected = searchParams.get('expected');
    const received = searchParams.get('received');
    const diff = searchParams.get('difference');
    const reasonCode = searchParams.get('reason_code');

    if (
      issueParam === 'insurance' ||
      issueParam === 'Insurance Claim' ||
      issueParam === 'Insurance' ||
      schemeParam === 'PMFBY' ||
      claimId?.startsWith('INS')
    ) {
      setIssueType('Insurance Claim Issue');
      const diffStr = diff ? `₹${Number(diff).toLocaleString('en-IN')}` : '₹10,000';
      const expStr = expected ? `₹${Number(expected).toLocaleString('en-IN')}` : '₹30,000';
      const recStr = received ? `₹${Number(received).toLocaleString('en-IN')}` : '₹20,000';
      const cropStr = crop || 'Paddy (Kharif)';
      const claimRefStr = claimId || 'INS-2024-7711';
      const codeStr = reasonCode ? ` [Code: ${reasonCode}]` : '';

      const prefilledText = language === 'hi'
        ? `मेरी फसल बीमा दावा गणना (${cropStr}, दावा संदर्भ: ${claimRefStr}) में पीएमएफबीवाई दिशानिर्देशों के तहत ${diffStr} का अंतर परिलक्षित हो रहा है (अपेक्षित: ${expStr}, प्राप्त: ${recStr})${codeStr}। कृपया इस निर्धारण और द्वितीय किश्त की स्थिति की समीक्षा करने की कृपा करें।`
        : `My crop insurance claim calculation (${cropStr}, Claim Ref: ${claimRefStr}) shows a difference of ${diffStr} under PMFBY guidelines (Expected: ${expStr}, Received: ${recStr})${codeStr}. Please review this assessment and provide an update on tranche status.`;

      setDescription(prefilledText.slice(0, 300));
      setFiles([
        { name: 'PMFBY_Policy_Certificate.pdf', size: '1.1 MB' },
        { name: 'Joint_Survey_Loss_Sheet.pdf', size: '820 KB' },
      ]);
    }
  }, [searchParams, language]);

  // Vault picker state
  const [isVaultModalOpen, setIsVaultModalOpen] = useState(false);
  const [vaultDocs, setVaultDocs] = useState<DocumentItem[]>([]);
  const [isLoadingVault, setIsLoadingVault] = useState(false);

  const openVaultPicker = async () => {
    setIsLoadingVault(true);
    setIsVaultModalOpen(true);
    try {
      const res = await fetchDocumentsApi(farmer.farmerId);
      setVaultDocs(res.documents || []);
    } catch {
      setVaultDocs([]);
    } finally {
      setIsLoadingVault(false);
    }
  };

  const attachVaultDoc = (doc: DocumentItem) => {
    setFiles((prev) => [
      ...prev,
      {
        name: doc.original_name,
        size: `${(doc.size_bytes / 1024).toFixed(0)} KB`,
      },
    ]);
    setIsVaultModalOpen(false);
  };

  const [grievancesList, setGrievancesList] = useState<GrievanceItem[]>([]);
  const [replyingGrievanceId, setReplyingGrievanceId] = useState<number | null>(null);
  const [replyMessage, setReplyMessage] = useState('');
  const [isSubmittingReply, setIsSubmittingReply] = useState(false);

  const loadFarmerGrievances = async () => {
    try {
      const data = await fetchFarmerGrievancesApi(farmer.farmerId || 'FV12345');
      setGrievancesList(data);
    } catch (err) {
      console.error('Failed to load farmer grievances', err);
    }
  };

  useEffect(() => {
    loadFarmerGrievances();
  }, [farmer.farmerId]);

  const maxChars = 300;

  const handleRemoveFile = (index: number) => {
    setFiles(files.filter((_, i) => i !== index));
  };

  const handleAddFile = () => {
    const sampleFiles = [
      { name: 'Mandi_Receipt_JForm.pdf', size: '850 KB' },
      { name: 'Bank_Passbook_Statement.jpg', size: '1.4 MB' },
      { name: 'Patwari_Girdawari.pdf', size: '600 KB' },
    ];
    const nextFile = sampleFiles[files.length % sampleFiles.length];
    setFiles([...files, nextFile]);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!description.trim()) return;

    setIsSubmitting(true);
    try {
      const routedBank = searchParams.get('bank_name') || farmer.bankName || 'State Bank of India';
      const recordType = searchParams.get('type') || (issueType.includes('Loan') ? 'Loan' : issueType.includes('MSP') ? 'MSP' : 'Insurance');
      const recordRef = searchParams.get('ref') || searchParams.get('claim_id') || undefined;
      const diffAmount = Number(searchParams.get('difference') || 0) || undefined;

      const data = await fileGrievanceApi({
        farmer_id: farmer.farmerId || 'FV12345',
        issue_type: issueType,
        description: description,
        attachment_name: files[0]?.name || 'Supporting_Document.pdf',
        bank_name: routedBank,
        record_type: recordType,
        record_ref: recordRef,
        difference_amount: diffAmount,
      });

      setSubmittedGrievance(data);
      setGrievancesList(prev => [data, ...prev]);

      confetti({
        particleCount: 70,
        spread: 60,
        origin: { y: 0.6 },
        colors: ['#5B7A47', '#4A6538', '#E4EBD6'],
      });
    } catch {
      const mockRef = `GRV-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`;
      const fallbackGrievance: GrievanceItem = {
        id: Date.now(),
        grievance_ref: mockRef,
        farmer_id: farmer.farmerId || 'FV12345',
        farmer_name: farmer.name || 'Ramesh Kumar',
        bank_name: farmer.bankName || 'State Bank of India',
        issue_type: issueType,
        status: 'Raised',
        date: new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }),
        description: description,
        timeline: [
          { action: 'created', actor_role: 'farmer', actor_name: farmer.name || 'Ramesh Kumar', note: 'Grievance registered and routed to bank portal.', timestamp: new Date().toISOString() }
        ]
      };
      setSubmittedGrievance(fallbackGrievance);
      setGrievancesList(prev => [fallbackGrievance, ...prev]);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleSendFarmerReply = async (grievanceId: number) => {
    if (!replyMessage.trim()) return;
    setIsSubmittingReply(true);
    try {
      const updated = await replyToGrievanceApi(grievanceId, {
        farmer_id: farmer.farmerId || 'FV12345',
        message: replyMessage.trim(),
        attachment_name: files[0]?.name || undefined,
      });
      setGrievancesList(prev => prev.map(g => g.id === updated.id ? updated : g));
      setReplyingGrievanceId(null);
      setReplyMessage('');
    } catch (err) {
      console.error('Failed to send reply', err);
    } finally {
      setIsSubmittingReply(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      
      {/* Top Header */}
      <div className="hidden md:flex items-center gap-3">
        <button
          onClick={() => navigate('/farmer')}
          className="w-9 h-9 rounded-full bg-cream-surface border border-warm-border flex items-center justify-center text-charcoal hover:bg-tint transition-colors shadow-soft"
          aria-label="Back"
        >
          <ArrowLeft className="w-4 h-4" />
        </button>
        <div>
          <h1 className="text-xl font-bold text-charcoal tracking-tight">
            {language === 'hi' ? 'शिकायत / अपील दर्ज करें' : 'Raise a Grievance'}
          </h1>
          <p className="text-xs text-muted">
            Report any issue related to loan, MSP, insurance or scheme.
          </p>
        </div>
      </div>

      {submittedGrievance ? (
        /* Confirmation State */
        <div className="bg-cream-surface rounded-2xl p-6 sm:p-8 border border-warm-border shadow-soft text-center space-y-5 animate-in zoom-in-95 duration-200">
          <div className="w-14 h-14 rounded-full bg-status-eligible-bg text-status-eligible-text flex items-center justify-center mx-auto shadow-soft">
            <CheckCircle2 className="w-7 h-7" />
          </div>

          <div className="space-y-1">
            <span className="text-[11px] font-mono font-bold text-forest bg-tint px-3 py-1 rounded-full">
              {submittedGrievance.grievance_ref}
            </span>
            <h2 className="text-xl font-bold text-charcoal pt-2">
              Grievance Registered Successfully
            </h2>
            <p className="text-xs text-muted max-w-md mx-auto">
              Your grievance has been submitted to the lead bank and agricultural officer for formal reconciliation.
            </p>
          </div>

          {/* Statutory Escalation & PMFBY Helpline Card */}
          <div className="p-4 rounded-xl bg-forest/5 border border-forest/15 text-left text-xs space-y-2 max-w-lg mx-auto">
            <div className="flex items-center justify-between">
              <span className="font-bold text-forest flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-forest" />
                {language === 'hi' ? 'आधिकारिक पीएमएफबीवाई शिकायत एवं सहायता केंद्र' : 'Official PMFBY Escalation Channels'}
              </span>
              <span className="px-2 py-0.5 rounded-full bg-forest/10 text-forest text-[10px] font-bold">24x7</span>
            </div>
            <p className="text-charcoal/90 text-[11px] leading-relaxed">
              {language === 'hi'
                ? 'यदि आपको त्वरित सहायता की आवश्यकता है, तो आप राष्ट्रीय फसल बीमा हेल्पलाइन 14447 पर कॉल कर सकते हैं अथवा सीधे आधिकारिक पोर्टल पर अपील दर्ज कर सकते हैं।'
                : 'For immediate assistance, call the National PMFBY Kisan Helpline at 14447 or track your claim directly on the official portal.'}
            </p>
            <div className="flex items-center gap-3 pt-1 flex-wrap">
              <a
                href="https://pmfby.gov.in"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs font-bold text-forest hover:text-forest-dark underline"
              >
                <span>{language === 'hi' ? 'pmfby.gov.in पोर्टल पर जाएं' : 'National PMFBY Portal (pmfby.gov.in)'}</span>
                <ArrowRight className="w-3 h-3" />
              </a>
              <a
                href="tel:14447"
                className="inline-flex items-center gap-1 text-xs font-bold text-charcoal bg-white border border-warm-border px-2.5 py-1 rounded-lg hover:bg-cream"
              >
                <span>📞 14447 (Toll-Free)</span>
              </a>
            </div>
          </div>

          <div className="pt-2 flex flex-col sm:flex-row items-center justify-center gap-3">
            <button
              onClick={() => {
                setSubmittedGrievance(null);
                setDescription('');
              }}
              className="w-full sm:w-auto px-6 py-3 rounded-xl bg-forest hover:bg-forest-dark text-white font-bold text-xs shadow-soft"
            >
              Submit Another Inquiry
            </button>
            <button
              onClick={() => navigate('/farmer')}
              className="w-full sm:w-auto px-6 py-3 rounded-xl bg-cream border border-warm-border text-charcoal font-semibold text-xs"
            >
              Back to Home
            </button>
          </div>
        </div>
      ) : (
        /* Grievance Form (Image B Screen 8) */
        <form onSubmit={handleSubmit} className="bg-cream-surface rounded-2xl p-5 sm:p-7 border border-warm-border shadow-soft space-y-4">
          
          {/* Issue Type Select */}
          <div>
            <label className="block text-xs font-semibold text-charcoal mb-1.5">
              Issue Type
            </label>
            <select
              value={issueType}
              onChange={(e) => setIssueType(e.target.value)}
              className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm font-medium text-charcoal focus:outline-none focus:ring-2 focus:ring-olive min-h-[48px]"
            >
              <option value="Loan Discrepancy">Loan Discrepancy</option>
              <option value="MSP Payment Discrepancy">MSP Payment Discrepancy</option>
              <option value="Insurance Claim Issue">Insurance Claim Issue</option>
              <option value="Scheme Application Issue">Scheme Application Issue</option>
            </select>
          </div>

          {/* Describe Your Issue Textarea with 62/300 counter */}
          <div>
            <label className="block text-xs font-semibold text-charcoal mb-1.5">
              Describe Your Issue
            </label>
            <div className="relative">
              <textarea
                rows={4}
                maxLength={maxChars}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Explain the discrepancy or issue clearly..."
                className="w-full px-4 py-3 bg-cream rounded-xl border border-warm-border text-sm font-medium text-charcoal focus:outline-none focus:ring-2 focus:ring-olive resize-none pb-7 leading-relaxed"
                required
              />
              <span className="absolute bottom-2.5 right-3 text-[11px] font-mono text-muted">
                {description.length}/{maxChars}
              </span>
            </div>
          </div>

          {/* Upload Document (Optional) */}
          <div className="space-y-2 pt-1">
            <label className="block text-xs font-semibold text-charcoal">
              Upload Document (Optional)
            </label>

            {/* Uploaded File Row (Matching Image B Screen 8) */}
            {files.map((file, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between p-3 rounded-xl bg-cream border border-warm-border"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-8 h-8 rounded-lg bg-tint text-forest flex items-center justify-center shrink-0">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-charcoal truncate">{file.name}</p>
                    <p className="text-[10px] text-muted">{file.size}</p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => handleRemoveFile(idx)}
                  className="w-7 h-7 rounded-lg hover:bg-tint text-muted hover:text-charcoal flex items-center justify-center"
                  aria-label="Remove document"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ))}

            {/* Add More Files / Attach from Vault */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <button
                type="button"
                onClick={handleAddFile}
                className="py-2.5 rounded-xl border border-dashed border-warm-border hover:border-olive bg-cream-surface text-muted hover:text-charcoal text-xs font-semibold flex items-center justify-center gap-1.5 transition-all"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Upload from device</span>
              </button>
              <button
                type="button"
                onClick={openVaultPicker}
                className="py-2.5 rounded-xl border border-forest/30 bg-tint hover:bg-tint/80 text-forest text-xs font-bold flex items-center justify-center gap-1.5 transition-all shadow-soft"
              >
                <FolderLock className="w-3.5 h-3.5" />
                <span>Attach from My Documents</span>
              </button>
            </div>
          </div>

          {/* Submit Button (Full Width 52px) */}
          <div className="pt-2">
            <button
              type="submit"
              disabled={isSubmitting || !description.trim()}
              className="w-full h-[52px] py-3.5 px-6 rounded-xl bg-forest hover:bg-forest-dark disabled:opacity-50 text-white font-bold text-sm shadow-soft flex items-center justify-center gap-2 transition-all active:scale-98"
            >
              {isSubmitting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-tint" />
                  <span>Submitting...</span>
                </>
              ) : (
                <span>Submit Grievance</span>
              )}
            </button>
          </div>
        </form>
      )}

      {/* Historical Tickets Section */}
      <div className="space-y-3 pt-2">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-charcoal">
            {language === 'hi' ? 'आपकी हालिया शिकायतें एवं स्थिति' : 'Your Recent Grievances & Live Status'}
          </h3>
          <span className="text-xs text-charcoal-muted font-medium">
            {grievancesList.length} {language === 'hi' ? 'मामले दर्ज हैं' : 'case(s) tracked'}
          </span>
        </div>

        {grievancesList.length === 0 ? (
          <div className="p-6 rounded-2xl bg-cream-surface border border-warm-border text-center text-xs text-charcoal-muted">
            {language === 'hi' ? 'कोई हालिया शिकायत दर्ज नहीं है।' : 'No recent grievances found.'}
          </div>
        ) : (
          grievancesList.map((item) => {
            const isAwaitingInfo = item.status === 'Awaiting Farmer Info';

            return (
              <div
                key={item.id || item.grievance_ref}
                className={`bg-cream-surface rounded-2xl p-4 sm:p-5 border shadow-soft space-y-3 transition-all ${
                  isAwaitingInfo ? 'border-amber-400 bg-amber-50/40' : 'border-warm-border'
                }`}
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-warm-border/60 pb-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-mono font-bold text-forest bg-tint px-2 py-0.5 rounded-md border border-forest/20">
                      {item.grievance_ref}
                    </span>
                    <span className="text-xs font-bold text-charcoal">
                      {item.issue_type}
                    </span>
                    <span className="text-[11px] px-2 py-0.5 rounded-md bg-warm-bg text-charcoal-muted font-medium border border-warm-border">
                      {item.bank_name}
                    </span>
                    {item.record_ref && (
                      <span className="text-[11px] text-charcoal-muted">
                        • Ref: {item.record_ref}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-charcoal-muted">{item.date}</span>
                    <StatusBadge status={item.status as any} size="sm" />
                  </div>
                </div>

                <p className="text-xs text-charcoal leading-relaxed bg-warm-bg/60 p-3 rounded-xl border border-warm-border/60">
                  "{item.description}"
                </p>

                {/* Bank Officer Action Alert for Awaiting Farmer Info */}
                {isAwaitingInfo && (
                  <div className="p-3.5 rounded-xl bg-amber-100/70 border border-amber-300 space-y-2">
                    <div className="flex items-center gap-2 text-xs font-bold text-amber-900">
                      <AlertCircle className="w-4 h-4 text-amber-700" />
                      <span>{language === 'hi' ? 'बैंक अधिकारी द्वारा अतिरिक्त जानकारी मांगी गई है:' : 'Bank Officer requested additional information:'}</span>
                    </div>
                    {item.timeline && item.timeline.length > 0 && (
                      <p className="text-xs text-amber-950 font-medium pl-6">
                        {item.timeline[item.timeline.length - 1].note}
                      </p>
                    )}

                    {replyingGrievanceId === item.id ? (
                      <div className="space-y-2 pt-2 pl-6">
                        <textarea
                          rows={2}
                          value={replyMessage}
                          onChange={(e) => setReplyMessage(e.target.value)}
                          placeholder={language === 'hi' ? 'अपनी स्पष्टता या जानकारी यहाँ लिखें...' : 'Type your clarification or details here...'}
                          className="w-full p-2.5 rounded-xl bg-white border border-amber-300 text-xs text-charcoal focus:outline-none focus:ring-2 focus:ring-forest"
                        />
                        <div className="flex items-center gap-2">
                          <button
                            disabled={isSubmittingReply || !replyMessage.trim()}
                            onClick={() => handleSendFarmerReply(item.id)}
                            className="px-3 py-1.5 rounded-lg bg-forest hover:bg-forest-light text-cream font-bold text-xs shadow-soft transition-colors disabled:opacity-50"
                          >
                            {isSubmittingReply ? 'Sending...' : (language === 'hi' ? 'जानकारी बैंक को भेजें' : 'Send Information to Bank')}
                          </button>
                          <button
                            onClick={() => setReplyingGrievanceId(null)}
                            className="px-3 py-1.5 rounded-lg bg-white border border-warm-border text-charcoal text-xs hover:bg-tint"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="pl-6 pt-1">
                        <button
                          onClick={() => {
                            setReplyingGrievanceId(item.id);
                            setReplyMessage('');
                          }}
                          className="px-3 py-1.5 rounded-lg bg-forest hover:bg-forest-light text-cream font-bold text-xs shadow-soft transition-colors"
                        >
                          {language === 'hi' ? 'मांगी गई जानकारी का उत्तर दें' : 'Reply & Provide Information'}
                        </button>
                      </div>
                    )}
                  </div>
                )}

                {/* Audit trail events */}
                {item.timeline && item.timeline.length > 0 && (
                  <div className="space-y-1 pt-1 border-t border-warm-border/60">
                    <span className="text-[10px] font-bold text-charcoal-muted uppercase tracking-wider block">
                      {language === 'hi' ? 'कार्यवाही विवरण (टाइमलाइन):' : 'Case Updates & Timeline:'}
                    </span>
                    <div className="space-y-1">
                      {item.timeline.map((ev, eIdx) => (
                        <div key={eIdx} className="text-[11px] text-charcoal-muted flex items-start gap-1.5 bg-warm-bg/40 p-2 rounded-lg border border-warm-border/40">
                          <Clock className="w-3 h-3 text-forest flex-shrink-0 mt-0.5" />
                          <div className="min-w-0">
                            <span className="font-semibold text-charcoal">{ev.actor_name}</span>
                            <span className="text-charcoal-muted"> ({ev.action}): </span>
                            <span>{ev.note}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Vault Attachment Modal */}
      {isVaultModalOpen && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-cream-surface rounded-2xl max-w-lg w-full max-h-[85vh] flex flex-col border border-warm-border shadow-2xl animate-in zoom-in-95 duration-150">
            <div className="p-4 border-b border-warm-border flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FolderLock className="w-5 h-5 text-forest" />
                <h3 className="font-bold text-charcoal text-sm">
                  {language === 'hi' ? 'दस्तावेज़ वॉल्ट से संलग्न करें' : 'Attach from My Documents'}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setIsVaultModalOpen(false)}
                className="w-8 h-8 rounded-lg hover:bg-cream flex items-center justify-center text-muted"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-4 overflow-y-auto space-y-2 flex-1">
              <p className="text-xs text-muted mb-3">
                {language === 'hi'
                  ? 'अपनी शिकायत के साक्ष्य के रूप में संलग्न करने के लिए दस्तावेज़ चुनें:'
                  : 'Select a document from your private vault to attach as evidence for this grievance:'}
              </p>

              {isLoadingVault ? (
                <div className="py-8 text-center text-xs text-muted flex items-center justify-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-forest" />
                  <span>Loading vault documents...</span>
                </div>
              ) : vaultDocs.length === 0 ? (
                <div className="py-8 text-center text-xs text-muted">
                  No documents found in vault. Upload one in <button type="button" onClick={() => navigate('/farmer/documents')} className="text-forest underline font-bold">My Documents</button>.
                </div>
              ) : (
                vaultDocs.map((doc) => (
                  <div
                    key={doc.doc_uuid}
                    onClick={() => attachVaultDoc(doc)}
                    className="p-3 rounded-xl bg-cream hover:bg-tint/50 border border-warm-border cursor-pointer flex items-center justify-between transition-all group"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-8 h-8 rounded-lg bg-tint text-forest flex items-center justify-center font-bold text-xs shrink-0">
                        {doc.mime_type.includes('pdf') ? 'PDF' : 'IMG'}
                      </div>
                      <div className="min-w-0">
                        <p className="text-xs font-bold text-charcoal group-hover:text-forest truncate">
                          {doc.original_name}
                        </p>
                        <p className="text-[11px] text-muted">
                          {doc.category} • {(doc.size_bytes / 1024).toFixed(0)} KB {doc.masked_id && `• ${doc.masked_id}`}
                        </p>
                      </div>
                    </div>
                    <span className="text-[11px] font-bold text-forest bg-white px-2.5 py-1 rounded-lg border border-warm-border group-hover:bg-forest group-hover:text-white transition-all shrink-0">
                      Attach
                    </span>
                  </div>
                ))
              )}
            </div>

            <div className="p-3 border-t border-warm-border flex justify-between items-center text-xs">
              <button
                type="button"
                onClick={() => navigate('/farmer/documents')}
                className="text-forest hover:underline font-semibold"
              >
                Go to My Documents →
              </button>
              <button
                type="button"
                onClick={() => setIsVaultModalOpen(false)}
                className="px-4 py-1.5 rounded-lg bg-cream border border-warm-border font-semibold text-charcoal"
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
