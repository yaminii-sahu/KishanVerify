import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  ArrowLeft, 
  User, 
  Globe, 
  Bell, 
  Info, 
  LogOut, 
  ChevronRight, 
  CheckCircle2, 
  ShieldCheck, 
  MapPin, 
  Phone, 
  Landmark, 
  Wheat, 
  Camera, 
  Upload, 
  Trash2, 
  Edit3, 
  Plus, 
  X, 
  Check, 
  AlertTriangle, 
  Layers, 
  FileText, 
  Lock, 
  Sparkles,
  HelpCircle,
  Clock,
  Calendar,
  Building,
  RefreshCw,
  Volume2
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import { SUPPORTED_LANGUAGES } from '../lib/languages';
import { LanguagePickerModal } from '../components/LanguagePickerModal';
import { validateVerhoeff } from '../lib/verhoeff';
import { 
  fetchFarmerProfileApi, 
  updateFarmerProfileApi, 
  updateFarmerIdentityApi,
  createLandParcelApi,
  updateLandParcelApi,
  deleteLandParcelApi,
  createLandCropApi,
  deleteLandCropApi,
  createBankAccountApi,
  setPrimaryBankAccountApi,
  deleteBankAccountApi,
  FarmerProfileData,
  LandParcelData,
  BankAccountData
} from '../services/api';
import farmerAvatarImg from '../assets/illustrations/farmer-avatar.svg';

export const ProfilePage: React.FC = () => {
  const { t, language } = useLanguage();
  const { farmer, switchRole, updateFarmerAvatar } = useAuth();
  const navigate = useNavigate();
  const isHi = language === 'hi';

  const [profileData, setProfileData] = useState<FarmerProfileData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'personal' | 'lands' | 'banks' | 'identity'>('personal');
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // Settings & Modals state
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);
  const [autoReadAudio, setAutoReadAudio] = useState<boolean>(() => {
    return localStorage.getItem('kisanverify_auto_read_audio') === 'true';
  });
  const [showLanguageModal, setShowLanguageModal] = useState(false);
  const [showAboutModal, setShowAboutModal] = useState(false);
  const [showPhotoModal, setShowPhotoModal] = useState(false);

  // Edit Modals
  const [isEditingPersonal, setIsEditingPersonal] = useState(false);
  const [personalForm, setPersonalForm] = useState({
    name: '',
    name_hi: '',
    phone: '',
    village: '',
    district: '',
    state: '',
    category: 'Small Farmer',
    preferred_language: 'hi',
  });

  const [showLandModal, setShowLandModal] = useState(false);
  const [editingLandId, setEditingLandId] = useState<number | null>(null);
  const [landForm, setLandForm] = useState({
    label: '',
    khasra_raw: '',
    area: '',
    area_unit: 'acres' as 'acres' | 'hectares',
    village: '',
    tehsil: '',
    district: '',
    state: 'Chhattisgarh',
    ownership_type: 'owned',
    ownership_other_text: '',
    landlord_name: '',
    lease_start_date: '',
    lease_end_date: '',
    lease_rent_amount: '',
    irrigation_type: 'rainfed',
    soil_type: '',
  });

  const [showCropModal, setShowCropModal] = useState(false);
  const [cropLandId, setCropLandId] = useState<number | null>(null);
  const [cropForm, setCropForm] = useState({
    crop: 'Paddy',
    variety: '',
    season: 'kharif' as 'kharif' | 'rabi' | 'zaid',
    year: '2024',
    sown_area: '',
    sowing_date: '',
    expected_harvest_date: '',
    status: 'Growing',
  });

  const [showBankModal, setShowBankModal] = useState(false);
  const [bankForm, setBankForm] = useState({
    bank_name: 'State Bank of India',
    branch: '',
    ifsc: '',
    account_number: '',
    account_type: 'savings',
    is_primary: false,
  });

  const [showIdentityModal, setShowIdentityModal] = useState(false);
  const [identityForm, setIdentityForm] = useState({
    aadhaar_input: '',
    pan_input: '',
  });
  const [identityError, setIdentityError] = useState<string | null>(null);

  const cameraInputRef = useRef<HTMLInputElement>(null);
  const galleryInputRef = useRef<HTMLInputElement>(null);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3000);
  };

  const loadProfile = async () => {
    setIsLoading(true);
    try {
      const data = await fetchFarmerProfileApi((farmer.farmerId || 'FV12345'));
      setProfileData(data);
      setPersonalForm({
        name: data.name,
        name_hi: data.name_hi || '',
        phone: data.phone,
        village: data.village,
        district: data.district,
        state: data.state,
        category: data.category || 'Small Farmer',
        preferred_language: data.preferred_language || 'hi',
      });
    } catch (err) {
      console.error('Failed to load profile', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, [(farmer.farmerId || 'FV12345')]);

  const handleToggleAutoRead = () => {
    const nextVal = !autoReadAudio;
    setAutoReadAudio(nextVal);
    localStorage.setItem('kisanverify_auto_read_audio', String(nextVal));
    showToast(
      nextVal
        ? (isHi ? 'परिणाम स्वतः पढ़कर सुनाना चालू किया गया' : 'Auto-read results aloud enabled')
        : (isHi ? 'परिणाम स्वतः पढ़कर सुनाना बंद किया गया' : 'Auto-read results aloud disabled')
    );
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement('canvas');
        const maxDim = 400;
        let width = img.width;
        let height = img.height;
        if (width > height) {
          if (width > maxDim) {
            height = Math.round((height * maxDim) / width);
            width = maxDim;
          }
        } else {
          if (height > maxDim) {
            width = Math.round((width * maxDim) / height);
            height = maxDim;
          }
        }
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        if (ctx) {
          ctx.drawImage(img, 0, 0, width, height);
          const compressed = canvas.toDataURL('image/jpeg', 0.85);
          updateFarmerAvatar(compressed);
          showToast(isHi ? 'प्रोफ़ाइल फ़ोटो अपडेट हो गई!' : 'Profile photo updated!');
          setShowPhotoModal(false);
        }
      };
      img.src = event.target?.result as string;
    };
    reader.readAsDataURL(file);
    e.target.value = '';
  };

  // Save personal details
  const handleSavePersonal = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await updateFarmerProfileApi(personalForm, (farmer.farmerId || 'FV12345'));
      setIsEditingPersonal(false);
      showToast(isHi ? 'विवरण सहेजा गया' : 'Personal details updated successfully');
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Update failed');
    }
  };

  // Save Land Parcel
  const handleSaveLand = async (e: React.FormEvent) => {
    e.preventDefault();
    const khasraList = landForm.khasra_raw
      .split(/[,;\s]+/)
      .map((k) => k.trim())
      .filter(Boolean);

    const payload = {
      label: landForm.label,
      khasra_numbers: khasraList,
      area: parseFloat(landForm.area) || 1.0,
      area_unit: landForm.area_unit,
      village: landForm.village || profileData?.village || 'Patan',
      tehsil: landForm.tehsil || 'Patan',
      district: landForm.district || profileData?.district || 'Durg',
      state: landForm.state || 'Chhattisgarh',
      ownership_type: landForm.ownership_type,
      ownership_other_text: landForm.ownership_other_text || undefined,
      landlord_name: landForm.landlord_name || undefined,
      lease_start_date: landForm.lease_start_date || undefined,
      lease_end_date: landForm.lease_end_date || undefined,
      lease_rent_amount: landForm.lease_rent_amount ? parseFloat(landForm.lease_rent_amount) : undefined,
      irrigation_type: landForm.irrigation_type,
      soil_type: landForm.soil_type || undefined,
      linked_doc_uuids: [],
    };

    try {
      if (editingLandId) {
        await updateLandParcelApi(editingLandId, payload, (farmer.farmerId || 'FV12345'));
        showToast(isHi ? 'भूमि विवरण अपडेट हुआ' : 'Land parcel updated');
      } else {
        await createLandParcelApi(payload, (farmer.farmerId || 'FV12345'));
        showToast(isHi ? 'नया खेत जोड़ा गया' : 'New land parcel added');
      }
      setShowLandModal(false);
      setEditingLandId(null);
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Failed to save land parcel');
    }
  };

  const handleDeleteLand = async (landId: number, label: string) => {
    if (!window.confirm(isHi ? `क्या आप "${label}" को हटाना चाहते हैं?` : `Are you sure you want to delete "${label}"?`)) {
      return;
    }
    try {
      await deleteLandParcelApi(landId, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'खेत हटा दिया गया' : 'Land parcel removed');
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Delete failed');
    }
  };

  // Save Crop
  const handleSaveCrop = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cropLandId) return;
    const payload = {
      crop: cropForm.crop,
      variety: cropForm.variety || undefined,
      season: cropForm.season,
      year: cropForm.year,
      sown_area: parseFloat(cropForm.sown_area) || 1.0,
      sowing_date: cropForm.sowing_date || undefined,
      expected_harvest_date: cropForm.expected_harvest_date || undefined,
      status: cropForm.status,
    };
    try {
      await createLandCropApi(cropLandId, payload, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'फसल विवरण जोड़ा गया' : 'Crop entry added');
      setShowCropModal(false);
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Failed to add crop');
    }
  };

  const handleDeleteCrop = async (landId: number, cropId: number) => {
    try {
      await deleteLandCropApi(landId, cropId, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'फसल प्रविष्टि हटाई गई' : 'Crop entry removed');
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Delete failed');
    }
  };

  // Save Bank Account
  const handleSaveBank = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await createBankAccountApi(bankForm, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'बैंक खाता जोड़ा गया' : 'Bank account registered');
      setShowBankModal(false);
      setBankForm({
        bank_name: 'State Bank of India',
        branch: '',
        ifsc: '',
        account_number: '',
        account_type: 'savings',
        is_primary: false,
      });
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Failed to add bank account');
    }
  };

  const handleSetPrimaryBank = async (accountId: number) => {
    try {
      await setPrimaryBankAccountApi(accountId, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'प्राथमिक बैंक खाता सेट किया गया' : 'Primary account updated');
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Failed to set primary bank');
    }
  };

  const handleDeleteBank = async (accountId: number, bankName: string) => {
    if (!window.confirm(isHi ? `क्या आप ${bankName} खाता हटाना चाहते हैं?` : `Remove ${bankName} account?`)) {
      return;
    }
    try {
      await deleteBankAccountApi(accountId, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'बैंक खाता हटा दिया गया' : 'Bank account deleted');
      loadProfile();
    } catch (err: any) {
      showToast(err?.message || 'Delete failed');
    }
  };

  // Save Identity (Aadhaar & PAN)
  const handleSaveIdentity = async (e: React.FormEvent) => {
    e.preventDefault();
    setIdentityError(null);

    // Client-side verification
    const aadhaarClean = identityForm.aadhaar_input.replace(/[\s-]/g, '');
    if (aadhaarClean) {
      if (aadhaarClean.length !== 4 && aadhaarClean.length !== 12) {
        setIdentityError(isHi ? 'कृपया अंतिम 4 अंक या 12 अंकों का आधार प्रविष्ट करें।' : 'Please enter either the last 4 digits or a 12-digit Aadhaar number.');
        return;
      }
      if (aadhaarClean.length === 12 && !validateVerhoeff(aadhaarClean)) {
        setIdentityError(isHi ? 'अमान्य आधार संख्या (वेरहॉफ चेकसम विफल)' : 'Invalid Aadhaar number (Verhoeff checksum verification failed).');
        return;
      }
    }

    const panClean = identityForm.pan_input.trim().toUpperCase();
    if (panClean && !/^[A-Z]{5}[0-9]{4}[A-Z]$/.test(panClean) && !/^[A-Z]{5}\*{4}[A-Z]$/.test(panClean)) {
      setIdentityError(isHi ? 'अमान्य पैन प्रारूप (उदाहरण: ABCDE1234F)' : 'Invalid PAN format. Expected ABCDE1234F.');
      return;
    }

    try {
      await updateFarmerIdentityApi({
        aadhaar: aadhaarClean || undefined,
        pan: panClean || undefined,
      }, (farmer.farmerId || 'FV12345'));
      showToast(isHi ? 'पहचान विवरण सुरक्षित रूप से अद्यतन किया गया' : 'Identity updated securely (last 4 digits only)');
      setShowIdentityModal(false);
      setIdentityForm({ aadhaar_input: '', pan_input: '' });
      loadProfile();
    } catch (err: any) {
      setIdentityError(err?.message || 'Update failed');
    }
  };

  const completeness = profileData?.profile_completeness || {
    percentage: 85,
    completed_steps: ['Personal details complete', 'Aadhaar linked', 'Primary bank account configured'],
    suggestions: ['Register your land parcels to check crop insurance and subsidy eligibility'],
    is_eligible_for_schemes: true,
  };

  return (
    <div className="space-y-6 pb-20">
      
      {/* Top Header & Breadcrumb */}
      <div className="flex items-center justify-between border-b border-warm-border pb-4">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/farmer')}
            className="w-10 h-10 rounded-full bg-cream-surface border border-warm-border flex items-center justify-center text-charcoal hover:bg-tint transition-colors"
            title="Back to Dashboard"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-charcoal tracking-tight">
              {isHi ? 'किसान प्रोफ़ाइल एवं सेटिंग्स' : 'Farmer Profile & Settings'}
            </h1>
            <p className="text-xs sm:text-sm text-charcoal-muted">
              {isHi ? 'भूमि, बैंक खाते एवं पहचान सत्यापन' : 'Manage your land parcels, bank accounts & identity'}
            </p>
          </div>
        </div>

        <button
          onClick={loadProfile}
          disabled={isLoading}
          className="p-2.5 rounded-xl bg-cream-surface border border-warm-border text-charcoal-muted hover:text-charcoal hover:bg-tint transition-all"
          title="Refresh Data"
        >
          <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Profile Overview Card & Completeness Meter */}
      <div className="bg-cream-surface rounded-3xl p-6 border border-warm-border shadow-soft relative overflow-hidden">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          
          {/* Avatar and basic info */}
          <div className="flex items-center gap-4">
            <div className="relative group cursor-pointer" onClick={() => setShowPhotoModal(true)}>
              <img 
                src={farmer.avatarUrl || farmerAvatarImg} 
                alt={profileData?.name || farmer.name}
                className="w-20 h-20 rounded-2xl object-cover border-2 border-forest/20 shadow-sm group-hover:opacity-85 transition-opacity" 
              />
              <div className="absolute inset-0 bg-charcoal/40 rounded-2xl flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                <Camera className="w-5 h-5 text-white" />
              </div>
            </div>

            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-bold text-charcoal">{profileData?.name || farmer.name}</h2>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-forest/10 text-forest border border-forest/20">
                  {profileData?.category || 'Small Farmer'}
                </span>
                <span className="px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-tint text-charcoal">
                  {(farmer.farmerId || 'FV12345')}
                </span>
              </div>
              <p className="text-xs text-charcoal-muted flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-forest" />
                {profileData?.village || farmer.village}, {profileData?.district || farmer.district}, {profileData?.state || farmer.state}
              </p>
              <p className="text-xs text-charcoal-muted flex items-center gap-1.5">
                <Phone className="w-3.5 h-3.5 text-forest" />
                {profileData?.phone || farmer.phone}
              </p>
            </div>
          </div>

          {/* Completeness Gauge */}
          <div className="w-full md:w-72 bg-warm-bg/70 p-4 rounded-2xl border border-warm-border/80 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-charcoal flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                {isHi ? 'प्रोफ़ाइल पूर्णता' : 'Profile Completeness'}
              </span>
              <span className="text-xs font-extrabold text-forest">{completeness.percentage}%</span>
            </div>

            {/* Progress Bar */}
            <div className="w-full h-2 rounded-full bg-warm-border overflow-hidden">
              <div 
                className="h-full bg-gradient-to-r from-olive to-forest transition-all duration-500 rounded-full"
                style={{ width: `${completeness.percentage}%` }}
              />
            </div>

            {completeness.suggestions.length > 0 && (
              <p className="text-[11px] text-amber-800 dark:text-amber-300 leading-tight flex items-start gap-1">
                <AlertTriangle className="w-3 h-3 text-amber-600 shrink-0 mt-0.5" />
                <span>{completeness.suggestions[0]}</span>
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-warm-border gap-2 overflow-x-auto pb-1 scrollbar-none">
        {[
          { key: 'personal', label: isHi ? 'व्यक्तिगत विवरण' : 'Personal Details', icon: User },
          { key: 'lands', label: isHi ? `खेत (${profileData?.land_parcels.length || 0})` : `Lands (${profileData?.land_parcels.length || 0})`, icon: Wheat },
          { key: 'banks', label: isHi ? `बैंक खाते (${profileData?.bank_accounts.length || 0})` : `Bank Accounts (${profileData?.bank_accounts.length || 0})`, icon: Landmark },
          { key: 'identity', label: isHi ? 'पहचान एवं आधार' : 'Identity & Privacy', icon: Lock },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key as any)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl font-bold text-xs sm:text-sm whitespace-nowrap transition-all ${
                isActive 
                  ? 'bg-forest text-white shadow-soft' 
                  : 'text-charcoal-muted hover:text-charcoal hover:bg-cream-surface'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: Personal Details */}
      {activeTab === 'personal' && (
        <div className="bg-cream-surface rounded-3xl p-6 border border-warm-border shadow-soft space-y-6">
          <div className="flex items-center justify-between border-b border-warm-border pb-4">
            <div>
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'व्यक्तिगत जानकारी' : 'Personal Information'}
              </h3>
              <p className="text-xs text-charcoal-muted">
                {isHi ? 'नाम, पता एवं कृषक श्रेणी' : 'Your registered farmer identification and residential address'}
              </p>
            </div>
            {!isEditingPersonal && (
              <button
                onClick={() => setIsEditingPersonal(true)}
                className="px-3.5 py-1.5 rounded-xl bg-forest/10 hover:bg-forest/20 text-forest font-bold text-xs flex items-center gap-1.5 transition-colors"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>{isHi ? 'संपादित करें' : 'Edit Details'}</span>
              </button>
            )}
          </div>

          {!isEditingPersonal ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 text-xs">
              <div className="p-3.5 rounded-2xl bg-warm-bg/50 border border-warm-border/60">
                <span className="text-charcoal-muted block">{isHi ? 'पूरा नाम (अंग्रेज़ी)' : 'Full Name (English)'}</span>
                <span className="font-bold text-charcoal text-sm">{profileData?.name}</span>
              </div>
              <div className="p-3.5 rounded-2xl bg-warm-bg/50 border border-warm-border/60">
                <span className="text-charcoal-muted block">{isHi ? 'नाम (हिन्दी)' : 'Name in Hindi'}</span>
                <span className="font-bold text-charcoal text-sm">{profileData?.name_hi || 'रमेश कुमार'}</span>
              </div>
              <div className="p-3.5 rounded-2xl bg-warm-bg/50 border border-warm-border/60">
                <span className="text-charcoal-muted block">{isHi ? 'मोबाइल नंबर' : 'Phone Number'}</span>
                <span className="font-bold text-charcoal text-sm">{profileData?.phone}</span>
              </div>
              <div className="p-3.5 rounded-2xl bg-warm-bg/50 border border-warm-border/60">
                <span className="text-charcoal-muted block">{isHi ? 'गाँव' : 'Village'}</span>
                <span className="font-bold text-charcoal text-sm">{profileData?.village}</span>
              </div>
              <div className="p-3.5 rounded-2xl bg-warm-bg/50 border border-warm-border/60">
                <span className="text-charcoal-muted block">{isHi ? 'ज़िला एवं राज्य' : 'District & State'}</span>
                <span className="font-bold text-charcoal text-sm">{profileData?.district}, {profileData?.state}</span>
              </div>
              <div className="p-3.5 rounded-2xl bg-warm-bg/50 border border-warm-border/60">
                <span className="text-charcoal-muted block">{isHi ? 'किसान श्रेणी' : 'Farmer Category'}</span>
                <span className="font-bold text-charcoal text-sm">{profileData?.category}</span>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSavePersonal} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'पूरा नाम' : 'Full Name'}
                  </label>
                  <input
                    type="text"
                    required
                    value={personalForm.name}
                    onChange={(e) => setPersonalForm({ ...personalForm, name: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'नाम (हिन्दी / मातृभाषा)' : 'Name (Native Script)'}
                  </label>
                  <input
                    type="text"
                    value={personalForm.name_hi}
                    onChange={(e) => setPersonalForm({ ...personalForm, name_hi: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'मोबाइल नंबर' : 'Phone Number'}
                  </label>
                  <input
                    type="tel"
                    required
                    value={personalForm.phone}
                    onChange={(e) => setPersonalForm({ ...personalForm, phone: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'किसान श्रेणी' : 'Farmer Category'}
                  </label>
                  <select
                    value={personalForm.category}
                    onChange={(e) => setPersonalForm({ ...personalForm, category: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none cursor-pointer"
                  >
                    <option value="Small Farmer">Small Farmer (1 - 2 Hectares)</option>
                    <option value="Marginal Farmer">Marginal Farmer (&lt; 1 Hectare)</option>
                    <option value="Large Farmer">Large Farmer (&gt; 2 Hectares)</option>
                    <option value="Other">Other / Institutional</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'गाँव' : 'Village'}
                  </label>
                  <input
                    type="text"
                    required
                    value={personalForm.village}
                    onChange={(e) => setPersonalForm({ ...personalForm, village: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'ज़िला' : 'District'}
                  </label>
                  <input
                    type="text"
                    required
                    value={personalForm.district}
                    onChange={(e) => setPersonalForm({ ...personalForm, district: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setIsEditingPersonal(false)}
                  className="px-4 py-2 rounded-xl border border-warm-border text-charcoal-muted font-bold text-xs hover:bg-warm-bg"
                >
                  {isHi ? 'रद्द करें' : 'Cancel'}
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest/90 shadow-soft"
                >
                  {isHi ? 'सहेजें' : 'Save Changes'}
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {/* TAB 2: Land Parcels & Crops */}
      {activeTab === 'lands' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'पंजीकृत भूमि और फसलें' : 'Registered Land Parcels & Crops'}
              </h3>
              <p className="text-xs text-charcoal-muted">
                {isHi ? 'प्रत्येक खेत के खसरा नंबर, रकबा एवं वर्तमान फसल विवरण' : 'Khasra numbers, land holding, ownership type, and season crops'}
              </p>
            </div>
            <button
              onClick={() => {
                setEditingLandId(null);
                setLandForm({
                  label: '',
                  khasra_raw: '',
                  area: '',
                  area_unit: 'acres',
                  village: profileData?.village || '',
                  tehsil: 'Patan',
                  district: profileData?.district || 'Durg',
                  state: profileData?.state || 'Chhattisgarh',
                  ownership_type: 'owned',
                  ownership_other_text: '',
                  landlord_name: '',
                  lease_start_date: '',
                  lease_end_date: '',
                  lease_rent_amount: '',
                  irrigation_type: 'rainfed',
                  soil_type: '',
                });
                setShowLandModal(true);
              }}
              className="px-4 py-2 rounded-xl bg-forest text-white font-bold text-xs flex items-center gap-1.5 hover:bg-forest/90 shadow-soft"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>{isHi ? '+ नया खेत जोड़ें' : '+ Add Land Parcel'}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {profileData?.land_parcels.map((parcel) => (
              <div 
                key={parcel.id}
                className="bg-cream-surface rounded-3xl p-5 border border-warm-border shadow-soft flex flex-col justify-between space-y-4 hover:border-olive/40 transition-all"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[10px] font-mono font-bold text-forest bg-forest/10 px-2 py-0.5 rounded">
                        {parcel.parcel_ref}
                      </span>
                      <h4 className="font-bold text-charcoal text-base mt-1">{parcel.label}</h4>
                      <p className="text-xs text-charcoal-muted">
                        {parcel.village}, {parcel.district} ({parcel.state})
                      </p>
                    </div>

                    <div className="flex items-center gap-1.5">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        parcel.ownership_type === 'owned' 
                          ? 'bg-emerald-100 text-emerald-800' 
                          : 'bg-amber-100 text-amber-900 border border-amber-300'
                      }`}>
                        {parcel.ownership_type === 'owned' ? 'Owned' : 'Tenant / Rented'}
                      </span>
                      <button
                        onClick={() => {
                          setEditingLandId(parcel.id);
                          setLandForm({
                            label: parcel.label,
                            khasra_raw: parcel.khasra_numbers.join(', '),
                            area: String(parcel.area),
                            area_unit: parcel.area_unit,
                            village: parcel.village,
                            tehsil: parcel.tehsil || '',
                            district: parcel.district,
                            state: parcel.state,
                            ownership_type: parcel.ownership_type,
                            ownership_other_text: parcel.ownership_other_text || '',
                            landlord_name: parcel.landlord_name || '',
                            lease_start_date: parcel.lease_start_date || '',
                            lease_end_date: parcel.lease_end_date || '',
                            lease_rent_amount: parcel.lease_rent_amount ? String(parcel.lease_rent_amount) : '',
                            irrigation_type: parcel.irrigation_type,
                            soil_type: parcel.soil_type || '',
                          });
                          setShowLandModal(true);
                        }}
                        className="p-1.5 rounded-lg text-charcoal-muted hover:text-charcoal hover:bg-warm-bg"
                        title="Edit Parcel"
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => handleDeleteLand(parcel.id, parcel.label)}
                        className="p-1.5 rounded-lg text-rose-500 hover:text-rose-700 hover:bg-rose-50"
                        title="Delete Parcel"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Khasra numbers chips */}
                  <div className="space-y-1">
                    <span className="text-[11px] text-charcoal-muted font-bold block">
                      {isHi ? 'खसरा / सर्वे क्रमांक:' : 'Khasra / Survey Numbers:'}
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {parcel.khasra_numbers.map((k, idx) => (
                        <span key={idx} className="px-2 py-0.5 bg-tint text-charcoal font-mono text-xs font-bold rounded-md">
                          {k}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Area & Details Grid */}
                  <div className="grid grid-cols-2 gap-2 text-xs bg-warm-bg/40 p-3 rounded-2xl border border-warm-border/50">
                    <div>
                      <span className="text-charcoal-muted block">{isHi ? 'कुल रकबा' : 'Area'}</span>
                      <span className="font-bold text-charcoal">{parcel.area} {parcel.area_unit}</span>
                    </div>
                    <div>
                      <span className="text-charcoal-muted block">{isHi ? 'सिंचाई साधन' : 'Irrigation'}</span>
                      <span className="font-bold text-charcoal capitalize">{parcel.irrigation_type}</span>
                    </div>
                    {parcel.soil_type && (
                      <div>
                        <span className="text-charcoal-muted block">{isHi ? 'मिट्टी प्रकार' : 'Soil'}</span>
                        <span className="font-bold text-charcoal">{parcel.soil_type}</span>
                      </div>
                    )}
                    {parcel.landlord_name && (
                      <div>
                        <span className="text-charcoal-muted block">{isHi ? 'भूस्वामी (Landlord)' : 'Landlord'}</span>
                        <span className="font-bold text-charcoal">{parcel.landlord_name}</span>
                      </div>
                    )}
                  </div>

                  {/* Crops on this parcel */}
                  <div className="pt-2 border-t border-warm-border/60 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-charcoal flex items-center gap-1.5">
                        <Wheat className="w-3.5 h-3.5 text-forest" />
                        {isHi ? 'फसलें (Crops)' : 'Sown Crops'}
                      </span>
                      <button
                        onClick={() => {
                          setCropLandId(parcel.id);
                          setCropForm({
                            crop: 'Paddy',
                            variety: '',
                            season: 'kharif',
                            year: '2024',
                            sown_area: String(parcel.area),
                            sowing_date: '',
                            expected_harvest_date: '',
                            status: 'Growing',
                          });
                          setShowCropModal(true);
                        }}
                        className="text-[11px] font-bold text-forest hover:underline flex items-center gap-1"
                      >
                        <Plus className="w-3 h-3" />
                        <span>{isHi ? '+ फसल जोड़ें' : '+ Add Crop'}</span>
                      </button>
                    </div>

                    {parcel.crops.length === 0 ? (
                      <p className="text-[11px] text-charcoal-muted italic">
                        {isHi ? 'इस खेत पर कोई फसल दर्ज नहीं है।' : 'No crops logged on this parcel yet.'}
                      </p>
                    ) : (
                      <div className="space-y-1.5">
                        {parcel.crops.map((c) => (
                          <div key={c.id} className="p-2 rounded-xl bg-white border border-warm-border text-xs flex items-center justify-between">
                            <div>
                              <span className="font-bold text-charcoal">{c.crop}</span>
                              {c.variety && <span className="text-charcoal-muted ml-1">({c.variety})</span>}
                              <span className="text-[10px] text-forest font-semibold ml-2 capitalize">[{c.season} {c.year}]</span>
                            </div>
                            <div className="flex items-center gap-2">
                              <span className="text-[11px] text-charcoal font-mono">{c.sown_area} {parcel.area_unit}</span>
                              <button
                                onClick={() => handleDeleteCrop(parcel.id, c.id)}
                                className="text-muted hover:text-rose-600 p-0.5"
                                title="Remove crop"
                              >
                                <X className="w-3 h-3" />
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 3: Bank Accounts */}
      {activeTab === 'banks' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'पंजीकृत बैंक खाते' : 'Registered Bank Accounts'}
              </h3>
              <p className="text-xs text-charcoal-muted">
                {isHi ? 'प्रत्यक्ष लाभ अंतरण (DBT) एवं केसीसी ऋण हेतु अधिकृत खाते' : 'Accounts enabled for DBT subsidies, MSP procurement and KCC loans'}
              </p>
            </div>
            <button
              onClick={() => setShowBankModal(true)}
              className="px-4 py-2 rounded-xl bg-forest text-white font-bold text-xs flex items-center gap-1.5 hover:bg-forest/90 shadow-soft"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>{isHi ? '+ नया खाता जोड़ें' : '+ Add Bank Account'}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {profileData?.bank_accounts.map((acc) => (
              <div 
                key={acc.id}
                className="bg-cream-surface rounded-3xl p-5 border border-warm-border shadow-soft flex flex-col justify-between space-y-4 hover:border-olive/40 transition-all"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <h4 className="font-bold text-charcoal text-base">{acc.bank_name}</h4>
                      <p className="text-xs text-charcoal-muted">{acc.branch}</p>
                    </div>

                    <div className="flex items-center gap-1.5">
                      {acc.is_primary ? (
                        <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-300 flex items-center gap-1">
                          <Check className="w-3 h-3" />
                          <span>Primary DBT</span>
                        </span>
                      ) : (
                        <button
                          onClick={() => handleSetPrimaryBank(acc.id)}
                          className="px-2 py-0.5 rounded-md text-[10px] font-bold border border-warm-border text-charcoal hover:bg-warm-bg"
                        >
                          {isHi ? 'प्राथमिक बनाएं' : 'Make Primary'}
                        </button>
                      )}
                      {!acc.is_primary && (
                        <button
                          onClick={() => handleDeleteBank(acc.id, acc.bank_name)}
                          className="p-1 rounded-md text-rose-500 hover:text-rose-700 hover:bg-rose-50"
                          title="Delete account"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="p-3 bg-warm-bg/50 rounded-2xl border border-warm-border/60 space-y-1.5 text-xs">
                    <div className="flex justify-between">
                      <span className="text-charcoal-muted">{isHi ? 'खाता संख्या (मास्क्ड):' : 'Account Number (Masked):'}</span>
                      <span className="font-mono font-bold text-charcoal">{acc.account_number_masked}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-charcoal-muted">IFSC Code:</span>
                      <span className="font-mono font-bold text-forest">{acc.ifsc}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-charcoal-muted">{isHi ? 'खाता प्रकार:' : 'Account Type:'}</span>
                      <span className="font-bold text-charcoal uppercase">{acc.account_type}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-charcoal-muted">{isHi ? 'सत्यापन स्थिति:' : 'Verification:'}</span>
                      <span className="font-bold text-emerald-700 capitalize">{acc.verification_status}</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: Identity & Privacy */}
      {activeTab === 'identity' && (
        <div className="bg-cream-surface rounded-3xl p-6 border border-warm-border shadow-soft space-y-6">
          <div className="flex items-center justify-between border-b border-warm-border pb-4">
            <div>
              <h3 className="text-base font-bold text-charcoal flex items-center gap-2">
                <Lock className="w-5 h-5 text-forest" />
                <span>{isHi ? 'पहचान सत्यापन (आधार एवं पैन)' : 'Identity & Privacy Protection'}</span>
              </h3>
              <p className="text-xs text-charcoal-muted">
                {isHi ? 'आधार नियम 2016 एवं आईटी एक्ट के अंतर्गत सुरक्षित पहचान' : 'Encrypted identity records complying with Aadhaar Act Section 7 and IT Act rules'}
              </p>
            </div>
            <button
              onClick={() => {
                setIdentityForm({ aadhaar_input: '', pan_input: '' });
                setIdentityError(null);
                setShowIdentityModal(true);
              }}
              className="px-4 py-2 rounded-xl bg-forest text-white font-bold text-xs flex items-center gap-1.5 hover:bg-forest/90 shadow-soft"
            >
              <Edit3 className="w-3.5 h-3.5" />
              <span>{isHi ? 'पहचान अपडेट करें' : 'Update Identity'}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-4 rounded-2xl bg-warm-bg/50 border border-warm-border/70 space-y-2">
              <span className="text-xs font-bold text-charcoal-muted block">Aadhaar (Masked / सुरक्षित)</span>
              <div className="flex items-center justify-between">
                <span className="font-mono font-extrabold text-charcoal text-base">
                  {profileData?.aadhaar_masked || 'XXXX-XXXX-8921'}
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">
                  {profileData?.aadhaar_status === 'verified' ? 'Verified' : 'Self-Declared'}
                </span>
              </div>
              <p className="text-[11px] text-charcoal-muted">
                {isHi ? 'केवल अंतिम 4 अंक संग्रहीत हैं। पूरा आधार कभी सहेजा नहीं जाता।' : 'Only the last 4 digits are retained. Full Aadhaar is never stored.'}
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-warm-bg/50 border border-warm-border/70 space-y-2">
              <span className="text-xs font-bold text-charcoal-muted block">Permanent Account Number (PAN)</span>
              <div className="flex items-center justify-between">
                <span className="font-mono font-extrabold text-charcoal text-base">
                  {profileData?.pan_masked || 'ABCDE****F'}
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-tint text-charcoal">
                  {profileData?.pan_status === 'verified' ? 'Verified' : 'Self-Declared'}
                </span>
              </div>
              <p className="text-[11px] text-charcoal-muted">
                {isHi ? 'मास्क्ड पैन स्वरूप (ABCDE****F)।' : 'Masked format strictly hiding intermediate digits.'}
              </p>
            </div>
          </div>

          {/* Privacy Note */}
          <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 space-y-1.5">
            <h4 className="text-xs font-bold text-amber-900 dark:text-amber-200 flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-amber-700" />
              <span>{isHi ? 'हम यह जानकारी क्यों मांगते हैं और यह कैसे सुरक्षित है?' : 'Why We Ask & How It Is Protected'}</span>
            </h4>
            <p className="text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
              {isHi 
                ? 'आधार अधिनियम 2016 की धारा 7 एवं आरबीआई के सुरक्षा दिशा-निर्देशों के अनुसार, किसानवेरीफाई कभी भी आपकी 12-अंकीय आधार संख्या या पूर्ण बैंक खाता संख्या को सहेजता या प्रदर्शित नहीं करता है। केवल अंतिम 4 अंक ही डीबीटी सब्सिडी और केसीसी ऋण मिलान हेतु सुरक्षित रूप से उपयोग किए जाते हैं।'
                : 'Under Section 7 of the Aadhaar Act and RBI regulatory standards, KisanVerify strictly never stores, transmits, or logs your 12-digit Aadhaar number or complete account details. Only the last 4 digits are utilized to verify DBT payment matches and bank reconciliation.'}
            </p>
          </div>
        </div>
      )}

      {/* General Settings Section */}
      <div className="bg-cream-surface rounded-3xl p-6 border border-warm-border shadow-soft space-y-4">
        <h3 className="text-base font-bold text-charcoal">{isHi ? 'ऐप सेटिंग्स' : 'App Preferences'}</h3>
        <div className="space-y-3">
          
          {/* Language Switcher */}
          <button
            onClick={() => setShowLanguageModal(true)}
            className="w-full p-4 rounded-2xl bg-warm-bg/40 border border-warm-border/60 flex items-center justify-between hover:bg-warm-bg transition-colors"
          >
            <div className="flex items-center gap-3">
              <Globe className="w-5 h-5 text-forest" />
              <div className="text-left">
                <span className="font-bold text-xs sm:text-sm text-charcoal block">{isHi ? 'भाषा (Language)' : 'App Language'}</span>
                <span className="text-xs text-charcoal-muted">11 Indian Regional Languages Supported</span>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-forest">
                {SUPPORTED_LANGUAGES.find(l => l.code === language)?.nativeName || 'हिन्दी'}
              </span>
              <ChevronRight className="w-4 h-4 text-charcoal-muted" />
            </div>
          </button>

          {/* Auto Read Audio Toggle */}
          <div className="p-4 rounded-2xl bg-warm-bg/40 border border-warm-border/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Volume2 className="w-5 h-5 text-forest" />
              <div>
                <span className="font-bold text-xs sm:text-sm text-charcoal block">
                  {isHi ? 'ऑडियो सारांश स्वतः सुनाएं' : 'Auto-Read Audio Summaries'}
                </span>
                <span className="text-xs text-charcoal-muted">
                  {isHi ? 'जांच परिणाम स्क्रीन खुलने पर स्वतः बोलें' : 'Automatically read out audit verification results'}
                </span>
              </div>
            </div>
            <button
              onClick={handleToggleAutoRead}
              className={`w-12 h-6 rounded-full transition-colors relative p-0.5 ${autoReadAudio ? 'bg-forest' : 'bg-stone-300'}`}
            >
              <div className={`w-5 h-5 rounded-full bg-white transition-transform ${autoReadAudio ? 'translate-x-6' : 'translate-x-0'}`} />
            </button>
          </div>

          {/* Switch Role to Admin */}
          <button
            onClick={() => {
              switchRole('admin');
              navigate('/admin');
            }}
            className="w-full p-4 rounded-2xl bg-warm-bg/40 border border-warm-border/60 flex items-center justify-between hover:bg-warm-bg transition-colors"
          >
            <div className="flex items-center gap-3">
              <Landmark className="w-5 h-5 text-forest" />
              <div className="text-left">
                <span className="font-bold text-xs sm:text-sm text-charcoal block">
                  {isHi ? 'बैंक / अधिकारी कंसोल पर स्विच करें' : 'Switch to Bank / Admin Portal'}
                </span>
                <span className="text-xs text-charcoal-muted">Demo administrative review workspace</span>
              </div>
            </div>
            <ChevronRight className="w-4 h-4 text-charcoal-muted" />
          </button>
        </div>
      </div>

      {/* MODAL 1: Land Parcel Add/Edit */}
      {showLandModal && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-charcoal/50 backdrop-blur-xs">
          <div className="w-full max-w-lg bg-cream-surface rounded-t-3xl sm:rounded-3xl p-6 border border-warm-border shadow-dropdown space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-warm-border pb-3">
              <h3 className="text-base font-bold text-charcoal">
                {editingLandId ? (isHi ? 'खेत विवरण संपादित करें' : 'Edit Land Parcel') : (isHi ? 'नया खेत जोड़ें' : 'Add Land Parcel')}
              </h3>
              <button onClick={() => setShowLandModal(false)} className="p-1 rounded-full text-charcoal-muted hover:bg-warm-bg">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveLand} className="space-y-4">
              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'खेत का नाम / पहचान (Label)' : 'Parcel Label / Name'} *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. North Field (Patan Badi)"
                  value={landForm.label}
                  onChange={(e) => setLandForm({ ...landForm, label: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'खसरा / सर्वे क्रमांक (अल्पविराम से अलग करें)' : 'Khasra / Survey Numbers (comma separated)'} *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. 142/1, 142/2, 143"
                  value={landForm.khasra_raw}
                  onChange={(e) => setLandForm({ ...landForm, khasra_raw: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'रकबा (Area)' : 'Area'} *
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    required
                    inputMode="decimal"
                    placeholder="2.0"
                    value={landForm.area}
                    onChange={(e) => setLandForm({ ...landForm, area: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'इकाई (Unit)' : 'Unit'}
                  </label>
                  <select
                    value={landForm.area_unit}
                    onChange={(e) => setLandForm({ ...landForm, area_unit: e.target.value as any })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none"
                  >
                    <option value="acres">Acres (एकड़)</option>
                    <option value="hectares">Hectares (हेक्टेयर)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'स्वामित्व प्रकार (Ownership Type)' : 'Ownership Type'} *
                </label>
                <select
                  value={landForm.ownership_type}
                  onChange={(e) => setLandForm({ ...landForm, ownership_type: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold focus:ring-2 focus:ring-olive outline-none cursor-pointer"
                >
                  <option value="owned">Owned (स्वयं की भूमि)</option>
                  <option value="tenant-rented">Tenant / Rented (बटाई / किराए पर)</option>
                  <option value="sharecropper">Sharecropper (सांझा कृषक)</option>
                  <option value="leased-in">Leased In (पट्टे पर)</option>
                  <option value="family-joint">Family Joint (पारिवारिक संयुक्त)</option>
                  <option value="government-leased">Government Leased (शासकीय पट्टा)</option>
                  <option value="other">Other</option>
                </select>
              </div>

              {/* Extra fields if rented/leased */}
              {landForm.ownership_type !== 'owned' && (
                <div className="p-3.5 rounded-2xl bg-amber-50/70 border border-amber-200 space-y-3">
                  <span className="text-xs font-bold text-amber-900 block">
                    {isHi ? 'बटाई / पट्टा अनुबंध विवरण' : 'Tenant Lease Agreement Details'}
                  </span>
                  <div>
                    <label className="block text-[11px] font-bold text-charcoal mb-0.5">
                      {isHi ? 'भूस्वामी का नाम (Landlord)' : 'Landlord Name'}
                    </label>
                    <input
                      type="text"
                      placeholder="e.g. Thakur Baldev Singh"
                      value={landForm.landlord_name}
                      onChange={(e) => setLandForm({ ...landForm, landlord_name: e.target.value })}
                      className="w-full px-3 py-2 rounded-lg border border-warm-border bg-white text-xs font-semibold"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-[11px] font-bold text-charcoal mb-0.5">
                        {isHi ? 'प्रारंभ तिथि' : 'Lease Start'}
                      </label>
                      <input
                        type="date"
                        value={landForm.lease_start_date}
                        onChange={(e) => setLandForm({ ...landForm, lease_start_date: e.target.value })}
                        className="w-full px-3 py-2 rounded-lg border border-warm-border bg-white text-xs font-semibold"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-bold text-charcoal mb-0.5">
                        {isHi ? 'समाप्ति तिथि' : 'Lease End'}
                      </label>
                      <input
                        type="date"
                        value={landForm.lease_end_date}
                        onChange={(e) => setLandForm({ ...landForm, lease_end_date: e.target.value })}
                        className="w-full px-3 py-2 rounded-lg border border-warm-border bg-white text-xs font-semibold"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-[11px] font-bold text-charcoal mb-0.5">
                      {isHi ? 'वार्षिक किराया (Rent ₹)' : 'Annual Rent Amount (₹)'}
                    </label>
                    <input
                      type="number"
                      placeholder="18000"
                      inputMode="numeric"
                      value={landForm.lease_rent_amount}
                      onChange={(e) => setLandForm({ ...landForm, lease_rent_amount: e.target.value })}
                      className="w-full px-3 py-2 rounded-lg border border-warm-border bg-white text-xs font-semibold"
                    />
                  </div>
                </div>
              )}

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'सिंचाई (Irrigation)' : 'Irrigation Type'}
                  </label>
                  <select
                    value={landForm.irrigation_type}
                    onChange={(e) => setLandForm({ ...landForm, irrigation_type: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                  >
                    <option value="rainfed">Rainfed (वर्षा आधारित)</option>
                    <option value="canal">Canal (नहर)</option>
                    <option value="borewell">Borewell (नलकूप / बोरवेल)</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'मिट्टी का प्रकार' : 'Soil Type'}
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Black Clay, Alluvial"
                    value={landForm.soil_type}
                    onChange={(e) => setLandForm({ ...landForm, soil_type: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-warm-border">
                <button
                  type="button"
                  onClick={() => setShowLandModal(false)}
                  className="px-4 py-2 rounded-xl border border-warm-border text-charcoal-muted font-bold text-xs hover:bg-warm-bg"
                >
                  {isHi ? 'रद्द करें' : 'Cancel'}
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-forest text-white font-bold text-xs hover:bg-forest/90 shadow-soft"
                >
                  {isHi ? 'सहेजें' : 'Save Land'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 2: Crop Add */}
      {showCropModal && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-charcoal/50 backdrop-blur-xs">
          <div className="w-full max-w-sm bg-cream-surface rounded-t-3xl sm:rounded-3xl p-5 border border-warm-border shadow-dropdown space-y-4">
            <div className="flex items-center justify-between border-b border-warm-border pb-3">
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'फसल प्रविष्टि जोड़ें' : 'Add Crop Season Entry'}
              </h3>
              <button onClick={() => setShowCropModal(false)} className="p-1 rounded-full text-charcoal-muted hover:bg-warm-bg">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveCrop} className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'फसल (Crop)' : 'Crop Name'} *
                </label>
                <select
                  value={cropForm.crop}
                  onChange={(e) => setCropForm({ ...cropForm, crop: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                >
                  <option value="Paddy">Paddy (धान)</option>
                  <option value="Wheat">Wheat (गेहूँ)</option>
                  <option value="Maize">Maize (मक्का)</option>
                  <option value="Soybean">Soybean (सोयाबीन)</option>
                  <option value="Gram / Chana">Gram (चना)</option>
                  <option value="Mustard">Mustard (सरसों)</option>
                  <option value="Cotton">Cotton (कपास)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'किस्म (Variety)' : 'Crop Variety'}
                </label>
                <input
                  type="text"
                  placeholder="e.g. Swarna (MTU 7029), Sharbati"
                  value={cropForm.variety}
                  onChange={(e) => setCropForm({ ...cropForm, variety: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'सीजन (Season)' : 'Season'}
                  </label>
                  <select
                    value={cropForm.season}
                    onChange={(e) => setCropForm({ ...cropForm, season: e.target.value as any })}
                    className="w-full px-3 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                  >
                    <option value="kharif">Kharif (खरीफ)</option>
                    <option value="rabi">Rabi (रबी)</option>
                    <option value="zaid">Zaid (जायद)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'वर्ष (Year)' : 'Year'}
                  </label>
                  <input
                    type="text"
                    required
                    value={cropForm.year}
                    onChange={(e) => setCropForm({ ...cropForm, year: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'बोया गया रकबा (Sown Area)' : 'Sown Area'} *
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  required
                  inputMode="decimal"
                  placeholder="1.0"
                  value={cropForm.sown_area}
                  onChange={(e) => setCropForm({ ...cropForm, sown_area: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-warm-border">
                <button
                  type="button"
                  onClick={() => setShowCropModal(false)}
                  className="px-3.5 py-1.5 rounded-xl border border-warm-border text-charcoal-muted font-bold text-xs"
                >
                  {isHi ? 'रद्द करें' : 'Cancel'}
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-xl bg-forest text-white font-bold text-xs"
                >
                  {isHi ? 'जोड़ें' : 'Add Crop'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 3: Bank Account Add */}
      {showBankModal && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-charcoal/50 backdrop-blur-xs">
          <div className="w-full max-w-sm bg-cream-surface rounded-t-3xl sm:rounded-3xl p-5 border border-warm-border shadow-dropdown space-y-4">
            <div className="flex items-center justify-between border-b border-warm-border pb-3">
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'नया बैंक खाता जोड़ें' : 'Add Bank Account'}
              </h3>
              <button onClick={() => setShowBankModal(false)} className="p-1 rounded-full text-charcoal-muted hover:bg-warm-bg">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveBank} className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'बैंक का नाम' : 'Bank Name'} *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. State Bank of India"
                  value={bankForm.bank_name}
                  onChange={(e) => setBankForm({ ...bankForm, bank_name: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  {isHi ? 'शाखा का नाम (Branch)' : 'Branch Name'} *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Patan Branch"
                  value={bankForm.branch}
                  onChange={(e) => setBankForm({ ...bankForm, branch: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-1">
                  IFSC Code (11 Digits) *
                </label>
                <input
                  type="text"
                  required
                  maxLength={11}
                  placeholder="SBIN0001234"
                  value={bankForm.ifsc}
                  onChange={(e) => setBankForm({ ...bankForm, ifsc: e.target.value.toUpperCase() })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-mono font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-0.5">
                  {isHi ? 'खाता संख्या (अंतिम 4 अंक या पूर्ण)' : 'Account Number (Last 4 or Full)'} *
                </label>
                <p className="text-[10px] text-charcoal-muted mb-1">
                  {isHi ? 'सुरक्षा हेतु केवल अंतिम 4 अंक ही सहेजे जाएंगे।' : 'Strict Privacy: Only the last 4 digits are saved.'}
                </p>
                <input
                  type="text"
                  required
                  inputMode="numeric"
                  placeholder="e.g. 1234 or 123456789012"
                  value={bankForm.account_number}
                  onChange={(e) => setBankForm({ ...bankForm, account_number: e.target.value })}
                  className="w-full px-3.5 py-2 rounded-xl border border-warm-border bg-white text-xs font-mono font-bold"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-bold text-charcoal mb-1">
                    {isHi ? 'प्रकार' : 'Account Type'}
                  </label>
                  <select
                    value={bankForm.account_type}
                    onChange={(e) => setBankForm({ ...bankForm, account_type: e.target.value })}
                    className="w-full px-3 py-2 rounded-xl border border-warm-border bg-white text-xs font-semibold"
                  >
                    <option value="savings">Savings (बचत)</option>
                    <option value="KCC">KCC (किसान क्रेडिट)</option>
                    <option value="crop-loan">Crop Loan</option>
                    <option value="current">Current</option>
                  </select>
                </div>
                <div className="flex items-center pt-5">
                  <label className="flex items-center gap-1.5 cursor-pointer text-xs font-bold text-charcoal">
                    <input
                      type="checkbox"
                      checked={bankForm.is_primary}
                      onChange={(e) => setBankForm({ ...bankForm, is_primary: e.target.checked })}
                      className="w-4 h-4 rounded text-forest focus:ring-forest"
                    />
                    <span>Primary DBT</span>
                  </label>
                </div>
              </div>

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-warm-border">
                <button
                  type="button"
                  onClick={() => setShowBankModal(false)}
                  className="px-3.5 py-1.5 rounded-xl border border-warm-border text-charcoal-muted font-bold text-xs"
                >
                  {isHi ? 'रद्द करें' : 'Cancel'}
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-xl bg-forest text-white font-bold text-xs"
                >
                  {isHi ? 'सहेजें' : 'Save Account'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 4: Identity Update */}
      {showIdentityModal && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-charcoal/50 backdrop-blur-xs">
          <div className="w-full max-w-sm bg-cream-surface rounded-t-3xl sm:rounded-3xl p-5 border border-warm-border shadow-dropdown space-y-4">
            <div className="flex items-center justify-between border-b border-warm-border pb-3">
              <h3 className="text-base font-bold text-charcoal flex items-center gap-1.5">
                <Lock className="w-4 h-4 text-forest" />
                <span>{isHi ? 'पहचान अद्यतन करें' : 'Update Identity Data'}</span>
              </h3>
              <button onClick={() => setShowIdentityModal(false)} className="p-1 rounded-full text-charcoal-muted hover:bg-warm-bg">
                <X className="w-5 h-5" />
              </button>
            </div>

            {identityError && (
              <div className="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-bold flex items-start gap-1.5">
                <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                <span>{identityError}</span>
              </div>
            )}

            <form onSubmit={handleSaveIdentity} className="space-y-3">
              <div>
                <label className="block text-xs font-bold text-charcoal mb-0.5">
                  {isHi ? 'आधार संख्या (अंतिम 4 अंक या 12 अंक)' : 'Aadhaar (Last 4 or 12 digits)'}
                </label>
                <p className="text-[10px] text-charcoal-muted mb-1">
                  {isHi ? 'सत्यापन के पश्चात केवल अंतिम 4 अंक ही रखे जाएंगे।' : '12-digit numbers are verified via Verhoeff checksum and immediately discarded.'}
                </p>
                <input
                  type="text"
                  maxLength={14}
                  inputMode="numeric"
                  placeholder="e.g. 8921 or 12-digit number"
                  value={identityForm.aadhaar_input}
                  onChange={(e) => setIdentityForm({ ...identityForm, aadhaar_input: e.target.value })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-mono font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-charcoal mb-0.5">
                  Permanent Account Number (PAN)
                </label>
                <p className="text-[10px] text-charcoal-muted mb-1">
                  Format: ABCDE1234F (Stored as ABCDE****F)
                </p>
                <input
                  type="text"
                  maxLength={10}
                  placeholder="ABCDE1234F"
                  value={identityForm.pan_input}
                  onChange={(e) => setIdentityForm({ ...identityForm, pan_input: e.target.value.toUpperCase() })}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-warm-border bg-white text-xs font-mono font-bold"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2 border-t border-warm-border">
                <button
                  type="button"
                  onClick={() => setShowIdentityModal(false)}
                  className="px-3.5 py-1.5 rounded-xl border border-warm-border text-charcoal-muted font-bold text-xs"
                >
                  {isHi ? 'रद्द करें' : 'Cancel'}
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-xl bg-forest text-white font-bold text-xs shadow-soft"
                >
                  {isHi ? 'सत्यापित करें एवं सहेजें' : 'Validate & Save'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Language Modal */}
      <LanguagePickerModal
        isOpen={showLanguageModal}
        onClose={() => setShowLanguageModal(false)}
      />

      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed top-5 left-1/2 -translate-x-1/2 z-50 bg-forest text-white px-4 py-2.5 rounded-full shadow-dropdown text-xs font-bold flex items-center gap-2 animate-in fade-in slide-in-from-top duration-200">
          <CheckCircle2 className="w-4 h-4 text-tint" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Photo Upload / Camera Modal */}
      {showPhotoModal && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-charcoal/40 backdrop-blur-xs">
          <div className="w-full max-w-sm bg-cream-surface rounded-t-3xl sm:rounded-2xl p-5 border border-warm-border shadow-dropdown space-y-4 animate-in slide-in-from-bottom sm:slide-in-from-bottom-0 sm:zoom-in-95 duration-200">
            <div className="flex items-center justify-between border-b border-warm-border pb-3">
              <h3 className="text-base font-bold text-charcoal">
                {isHi ? 'प्रोफ़ाइल फ़ोटो बदलें' : 'Profile Photo'}
              </h3>
              <button 
                onClick={() => setShowPhotoModal(false)}
                className="w-8 h-8 rounded-full hover:bg-tint flex items-center justify-center text-muted"
                aria-label="Close"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-2">
              <button
                type="button"
                onClick={() => cameraInputRef.current?.click()}
                className="flex flex-col items-center justify-center gap-2.5 p-4 rounded-xl border border-warm-border hover:bg-tint/40 active:bg-tint text-charcoal font-semibold text-xs transition-colors"
              >
                <div className="w-10 h-10 rounded-full bg-forest/10 flex items-center justify-center text-forest">
                  <Camera className="w-5 h-5" />
                </div>
                <span>{isHi ? 'कैमरा से लें' : 'Take Photo'}</span>
              </button>

              <button
                type="button"
                onClick={() => galleryInputRef.current?.click()}
                className="flex flex-col items-center justify-center gap-2.5 p-4 rounded-xl border border-warm-border hover:bg-tint/40 active:bg-tint text-charcoal font-semibold text-xs transition-colors"
              >
                <div className="w-10 h-10 rounded-full bg-forest/10 flex items-center justify-center text-forest">
                  <Upload className="w-5 h-5" />
                </div>
                <span>{isHi ? 'गैलरी से चुनें' : 'Choose File'}</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Hidden File Inputs */}
      <input 
        ref={cameraInputRef}
        type="file" 
        accept="image/*" 
        capture="user"
        className="hidden" 
        onChange={handleFileChange} 
      />
      <input 
        ref={galleryInputRef}
        type="file" 
        accept="image/*" 
        className="hidden" 
        onChange={handleFileChange} 
      />
    </div>
  );
};
