import { useState, useEffect, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ArrowLeft, Plus, Trash2, Edit2, X, Save, FileSpreadsheet, Check, FolderPlus, Tag } from 'lucide-react';
import api from '../services/api';
import { showToast } from '../components/Toast';

interface Props { category: string; onBack: () => void; }

export default function VendorDataManager({ category, onBack }: Props) {
  const [items, setItems] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'items' | 'categories'>('items');
  const [filterCat, setFilterCat] = useState<string>('');
  const [showAdd, setShowAdd] = useState(false);
  const [showAddCat, setShowAddCat] = useState(false);
  const [showExcelImport, setShowExcelImport] = useState(false);
  const [importStep, setImportStep] = useState<'info' | 'validating' | 'preview'>('info');
  const [excelPreview, setExcelPreview] = useState<any[]>([]);
  const [excelError, setExcelError] = useState('');
  const [importing, setImporting] = useState(false);
  const [validationChecks, setValidationChecks] = useState<{label:string;done:boolean}[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [editId, setEditId] = useState<number | null>(null);
  const [form, setForm] = useState<any>({});
  const [catForm, setCatForm] = useState({ name: '', description: '' });

  const EMOJI: Record<string,string> = { gym:'🏋️', restaurant:'🍽️', grocery:'🛒' };
  const LABELS: Record<string,string> = { gym:'Plans & Trainers', restaurant:'Menu Items', grocery:'Products' };
  const ITEM_LABEL: Record<string,string> = { gym:'Plan/Trainer', restaurant:'Menu Item', grocery:'Product' };

  const load = useCallback(async () => {
    try {
      if (category === 'grocery') {
        const [p, c] = await Promise.all([api.vendorListProducts(), api.vendorListGroceryCategories()]);
        setItems(p); setCategories(c);
      } else if (category === 'restaurant') {
        const [m, c] = await Promise.all([api.vendorListMenu(), api.vendorListRestaurantCategories()]);
        setItems(m); setCategories(c);
      } else if (category === 'gym') {
        const [p, t] = await Promise.all([api.vendorListPlans(), api.vendorListTrainers()]);
        setItems([...p.map((x:any)=>({...x,_type:'plan'})), ...t.map((x:any)=>({...x,_type:'trainer'}))]);
        setCategories([{id:'plans',name:'Membership Plans',product_count:p.length},{id:'trainers',name:'Trainers',product_count:t.length}]);
      }
    } catch {} finally { setLoading(false); }
  }, [category]);

  useEffect(() => { load(); }, [load]);

  // Filter items by category
  const filteredItems = filterCat ? items.filter(i => (i.category || '') === filterCat) : items;

  // ── Item CRUD ──
  const handleAdd = async () => {
    try {
      if (category === 'grocery') await api.vendorCreateProduct(form);
      else if (category === 'restaurant') await api.vendorCreateMenuItem(form);
      else if (category === 'gym' && form._type === 'trainer') await api.vendorCreateTrainer(form);
      else if (category === 'gym') await api.vendorCreatePlan(form);
      showToast('Added!', '✅', 'success'); setShowAdd(false); setForm({}); load();
    } catch (e:any) { showToast(typeof e.detail === 'string' ? e.detail : 'Failed', '❌', 'warning'); }
  };

  const handleUpdate = async (id: number) => {
    try {
      if (category === 'grocery') await api.vendorUpdateProduct(id, form);
      else if (category === 'restaurant') await api.vendorUpdateMenuItem(id, form);
      else if (category === 'gym' && form._type === 'trainer') await api.vendorUpdateTrainer(id, form);
      else if (category === 'gym') await api.vendorUpdatePlan(id, form);
      showToast('Updated!', '✅', 'success'); setEditId(null); setForm({}); load();
    } catch { showToast('Failed', '❌', 'warning'); }
  };

  const handleDelete = async (id: number, type?: string) => {
    if (!confirm('Delete this item?')) return;
    try {
      if (category === 'grocery') await api.vendorDeleteProduct(id);
      else if (category === 'restaurant') await api.vendorDeleteMenuItem(id);
      else if (category === 'gym' && type === 'trainer') await api.vendorDeleteTrainer(id);
      else if (category === 'gym') await api.vendorDeletePlan(id);
      showToast('Deleted', '🗑️', 'info'); load();
    } catch { showToast('Failed', '❌', 'warning'); }
  };

  // ── Category CRUD ──
  const handleAddCategory = async () => {
    if (!catForm.name.trim()) return showToast('Category name required', '❌', 'warning');
    try {
      if (category === 'grocery') await api.vendorCreateGroceryCategory(catForm);
      else if (category === 'restaurant') await api.vendorCreateRestaurantCategory(catForm);
      showToast('Category added!', '📁', 'success'); setShowAddCat(false); setCatForm({name:'',description:''}); load();
    } catch (e:any) { showToast(typeof e.detail === 'string' ? e.detail : 'Failed', '❌', 'warning'); }
  };

  const handleDeleteCategory = async (id: number) => {
    if (!confirm('Delete category? Items will be uncategorized.')) return;
    try {
      if (category === 'grocery') await api.vendorDeleteGroceryCategory(id);
      else if (category === 'restaurant') await api.vendorDeleteRestaurantCategory(id);
      showToast('Category deleted', '🗑️', 'info'); load();
    } catch { showToast('Failed', '❌', 'warning'); }
  };

  // ── Excel Import ──
  const openImportDialog = () => { setShowExcelImport(true); setImportStep('info'); setExcelPreview([]); setExcelError(''); };

  const handleExcelFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; if (!file) return;
    setExcelError(''); setExcelPreview([]);
    const reader = new FileReader();
    reader.onload = (evt) => {
      try {
        const text = evt.target?.result as string;
        const lines = text.split('\n').map(l => l.trim()).filter(l => l);
        if (lines.length < 2) { setExcelError('File needs header + data rows'); return; }
        const headers = lines[0].split(',').map(h => h.trim().toLowerCase().replace(/"/g, ''));
        if (!headers.includes('name') || !headers.includes('price')) { setExcelError('Missing required columns: name, price'); return; }
        const parsed: any[] = [];
        for (let i = 1; i < lines.length; i++) {
          const values = lines[i].match(/(".*?"|[^",]+)(?=\s*,|\s*$)/g)?.map(v => v.replace(/^"|"$/g,'').trim()) || [];
          const row: any = {}; headers.forEach((h, idx) => { row[h] = values[idx] || ''; });
          if (row.name && row.price) {
            if (category === 'restaurant') {
              const veg = (row.is_vegetarian || row.veg || '').toLowerCase();
              const spicy = (row.is_spicy || row.spicy || '').toLowerCase();
              parsed.push({ name: row.name, price: parseFloat(row.price)||0, category: row.category||'Main Course',
                is_vegetarian: ['true','yes','1','veg'].includes(veg), is_spicy: ['true','yes','1'].includes(spicy), description: row.description||'' });
            } else {
              parsed.push({ name: row.name, price: parseFloat(row.price)||0, category: row.category||'General',
                unit: row.unit||'piece', stock: parseInt(row.stock||row.stock_quantity||'0')||0, description: row.description||'' });
            }
          }
        }
        if (!parsed.length) { setExcelError('No valid rows found'); return; }
        setExcelPreview(parsed);
        setImportStep('validating');
        const checks = [
          {label:'Checking columns...',delay:0},{label:'Validating data...',delay:800},
          {label:'Mapping categories...',delay:1600},{label:'Preparing preview...',delay:2400},
        ];
        setValidationChecks(checks.map(c=>({label:c.label,done:false})));
        checks.forEach((c,i) => { setTimeout(() => setValidationChecks(prev => prev.map((p,j) => j<=i?{...p,done:true}:p)), c.delay); });
        setTimeout(() => setImportStep('preview'), 3000);
      } catch { setExcelError('Failed to parse file'); }
    };
    reader.readAsText(file);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleBulkImport = async () => {
    if (!excelPreview.length) return;
    setImporting(true);
    try {
      let result;
      if (category === 'restaurant') {
        result = await api.vendorBulkCreateMenuItems(excelPreview);
      } else {
        result = await api.vendorBulkCreateProducts(excelPreview);
      }
      showToast(`${result.created} items imported!`, '✅', 'success', 'Import Complete');
      if (result.errors?.length) showToast(`${result.errors.length} rows had issues`, '⚠️', 'warning');
      setShowExcelImport(false); setExcelPreview([]); setImportStep('info'); load();
    } catch { showToast('Import failed', '❌', 'warning'); }
    finally { setImporting(false); }
  };

  const set = (k:string,v:any) => setForm((p:any)=>({...p,[k]:v}));

  if (loading) return <div className="min-h-screen bg-[#111b21] flex items-center justify-center"><div className="w-8 h-8 border-2 border-[#00a884]/30 border-t-[#00a884] rounded-full animate-spin"/></div>;

  return (
    <div className="min-h-screen bg-[#111b21] text-[#e9edef]">
      {/* Header */}
      <header className="bg-[#202c33] border-b border-[#2a3942] sticky top-0 z-50">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={onBack} className="p-2 text-[#aebac1] hover:bg-[#374248] rounded-full"><ArrowLeft className="w-5 h-5"/></button>
            <span className="text-xl">{EMOJI[category]}</span>
            <h1 className="text-lg font-bold">{LABELS[category]||'Data'}</h1>
          </div>
          <div className="flex gap-2">
            {category !== 'gym' && (
              <input ref={fileInputRef} type="file" accept=".csv,.txt" onChange={handleExcelFile} className="hidden"/>
            )}
            {category !== 'gym' && (
              <button onClick={openImportDialog} className="px-3 py-2 text-xs text-[#d1d7db] border border-[#3b4a54] rounded-lg hover:bg-[#2a3942] flex items-center gap-1.5">
                <FileSpreadsheet className="w-4 h-4"/> Import CSV
              </button>
            )}
            <button onClick={() => { setShowAdd(true); setForm(category==='gym'?{_type:'plan'}:{}); }}
              className="px-3 py-2 text-xs bg-[#00a884] hover:bg-[#06cf9c] text-white rounded-lg flex items-center gap-1.5">
              <Plus className="w-4 h-4"/> Add {ITEM_LABEL[category]}
            </button>
          </div>
        </div>
      </header>

      {/* Tabs: Items | Categories */}
      <div className="max-w-5xl mx-auto px-4 pt-3">
        <div className="flex gap-1 border-b border-[#2a3942]">
          <button onClick={() => { setActiveTab('items'); setFilterCat(''); }}
            className={`px-4 py-2 text-sm font-medium border-b-2 -mb-[1px] ${activeTab==='items'?'text-[#00a884] border-[#00a884]':'text-[#8696a0] border-transparent hover:text-[#e9edef]'}`}>
            📦 {LABELS[category]} ({items.length})
          </button>
          {category !== 'gym' && (
            <button onClick={() => setActiveTab('categories')}
              className={`px-4 py-2 text-sm font-medium border-b-2 -mb-[1px] ${activeTab==='categories'?'text-[#00a884] border-[#00a884]':'text-[#8696a0] border-transparent hover:text-[#e9edef]'}`}>
              📂 Categories ({categories.length})
            </button>
          )}
        </div>
      </div>

      <main className="max-w-5xl mx-auto px-4 py-4">
        {/* ── CATEGORIES TAB ── */}
        {activeTab === 'categories' && category !== 'gym' && (
          <div className="space-y-3">
            <div className="flex justify-end mb-2">
              <button onClick={() => setShowAddCat(true)} className="px-4 py-2 text-sm bg-[#00a884] text-white rounded-lg flex items-center gap-2">
                <FolderPlus className="w-4 h-4"/> New Category
              </button>
            </div>
            {categories.length === 0 ? (
              <div className="text-center py-12 text-[#8696a0]">
                <Tag className="w-10 h-10 mx-auto mb-3 opacity-30"/>
                <p>No categories yet. Add categories first, then add items to them.</p>
              </div>
            ) : categories.map((c:any) => (
              <div key={c.id} className="bg-[#202c33] rounded-xl border border-[#2a3942] p-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-[#00a884]/20 rounded-lg flex items-center justify-center"><Tag className="w-5 h-5 text-[#00a884]"/></div>
                  <div>
                    <h3 className="text-[#e9edef] font-medium">{c.name}</h3>
                    <p className="text-xs text-[#8696a0]">{c.product_count || c.item_count || 0} items {c.description ? `• ${c.description}` : ''}</p>
                  </div>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => { setActiveTab('items'); setFilterCat(c.name); }} className="px-3 py-1.5 text-xs text-[#00a884] border border-[#00a884]/30 rounded-lg hover:bg-[#00a884]/10">View Items</button>
                  <button onClick={() => handleDeleteCategory(c.id)} className="p-2 text-red-400/60 hover:text-red-400 hover:bg-red-500/10 rounded-lg"><Trash2 className="w-4 h-4"/></button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* ── ITEMS TAB ── */}
        {activeTab === 'items' && (
          <div className="space-y-3">
            {/* Category filter chips */}
            {categories.length > 0 && category !== 'gym' && (
              <div className="flex flex-wrap gap-2 mb-3">
                <button onClick={() => setFilterCat('')}
                  className={`px-3 py-1 text-xs rounded-full border ${!filterCat ? 'bg-[#00a884] text-white border-[#00a884]' : 'text-[#8696a0] border-[#3b4a54] hover:border-[#00a884]'}`}>
                  All ({items.length})
                </button>
                {categories.map((c:any) => (
                  <button key={c.id} onClick={() => setFilterCat(c.name)}
                    className={`px-3 py-1 text-xs rounded-full border ${filterCat === c.name ? 'bg-[#00a884] text-white border-[#00a884]' : 'text-[#8696a0] border-[#3b4a54] hover:border-[#00a884]'}`}>
                    {c.name} ({c.product_count || c.item_count || 0})
                  </button>
                ))}
              </div>
            )}

            {filteredItems.length === 0 ? (
              <div className="text-center py-12 text-[#8696a0]">
                <p>{filterCat ? `No items in "${filterCat}"` : 'No items yet'}</p>
                <p className="text-sm mt-1">Add items using the button above{category !== 'gym' ? ' or import from CSV' : ''}.</p>
              </div>
            ) : filteredItems.map(item => (
              <div key={`${item._type||'i'}-${item.id}`} className="bg-[#202c33] rounded-xl border border-[#2a3942] p-4">
                {editId === item.id ? (
                  <div className="space-y-2">
                    <ItemForm category={category} form={form} set={set} categories={categories} />
                    <div className="flex gap-2 justify-end pt-2">
                      <button onClick={() => { setEditId(null); setForm({}); }} className="px-3 py-1.5 text-sm text-[#8696a0]">Cancel</button>
                      <button onClick={() => handleUpdate(item.id)} className="px-4 py-1.5 text-sm bg-[#00a884] text-white rounded-lg flex items-center gap-1"><Save className="w-3 h-3"/> Save</button>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <h3 className="text-[#e9edef] font-medium">{item.name}</h3>
                        {item._type === 'trainer' && <span className="text-[10px] px-2 py-0.5 bg-blue-500/20 text-blue-400 rounded-full border border-blue-500/30">Trainer</span>}
                        {item._type === 'plan' && <span className="text-[10px] px-2 py-0.5 bg-green-500/20 text-green-400 rounded-full border border-green-500/30">Plan</span>}
                        {item.is_vegetarian && <span className="text-[10px] px-2 py-0.5 bg-green-500/20 text-green-400 rounded-full">🥬 Veg</span>}
                        {item.is_spicy && <span className="text-[10px]">🌶️</span>}
                        {item.category && <span className="text-[10px] px-2 py-0.5 bg-[#2a3942] text-[#8696a0] rounded-full">{item.category}</span>}
                      </div>
                      <div className="flex gap-4 mt-1 text-sm text-[#8696a0]">
                        {item.price != null && <span>₹{item.price}</span>}
                        {item.unit && <span>per {item.unit}</span>}
                        {item.stock_quantity != null && <span>Stock: {item.stock_quantity}</span>}
                        {item.duration_months && <span>{item.duration_months} months</span>}
                        {item.specialization && <span>{item.specialization}</span>}
                        {item.hourly_rate && <span>₹{item.hourly_rate}/hr</span>}
                      </div>
                      {item.description && <p className="text-xs text-[#667781] mt-1 truncate max-w-md">{item.description}</p>}
                    </div>
                    <div className="flex gap-1">
                      <button onClick={() => { setEditId(item.id); setForm({...item}); }} className="p-2 text-[#8696a0] hover:text-[#e9edef] hover:bg-[#2a3942] rounded-lg"><Edit2 className="w-4 h-4"/></button>
                      <button onClick={() => handleDelete(item.id, item._type)} className="p-2 text-red-400/60 hover:text-red-400 hover:bg-red-500/10 rounded-lg"><Trash2 className="w-4 h-4"/></button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>

      {/* ── Add Item Modal ── */}
      <AnimatePresence>
        {showAdd && (
          <Modal title={`Add ${ITEM_LABEL[category]}`} onClose={() => setShowAdd(false)}>
            {category === 'gym' && (
              <div className="flex gap-2 mb-3">
                <button onClick={() => set('_type','plan')} className={`px-3 py-1 text-sm rounded-lg ${form._type !== 'trainer' ? 'bg-[#00a884] text-white' : 'bg-[#2a3942] text-[#8696a0]'}`}>Plan</button>
                <button onClick={() => set('_type','trainer')} className={`px-3 py-1 text-sm rounded-lg ${form._type === 'trainer' ? 'bg-[#00a884] text-white' : 'bg-[#2a3942] text-[#8696a0]'}`}>Trainer</button>
              </div>
            )}
            <ItemForm category={category} form={form} set={set} categories={categories} />
            <div className="flex gap-3 justify-end mt-4">
              <button onClick={() => setShowAdd(false)} className="px-4 py-2 text-sm text-[#8696a0]">Cancel</button>
              <button onClick={handleAdd} className="px-6 py-2 text-sm bg-[#00a884] text-white rounded-lg">Add</button>
            </div>
          </Modal>
        )}
      </AnimatePresence>

      {/* ── Add Category Modal ── */}
      <AnimatePresence>
        {showAddCat && (
          <Modal title="New Category" onClose={() => setShowAddCat(false)}>
            <Inp label="Category Name" value={catForm.name} onChange={(v: string) => setCatForm(p=>({...p,name:v}))} placeholder="e.g. Fruits & Vegetables"/>
            <Inp label="Description (optional)" value={catForm.description} onChange={(v: string) => setCatForm(p=>({...p,description:v}))}/>
            <div className="flex gap-3 justify-end mt-4">
              <button onClick={() => setShowAddCat(false)} className="px-4 py-2 text-sm text-[#8696a0]">Cancel</button>
              <button onClick={handleAddCategory} className="px-6 py-2 text-sm bg-[#00a884] text-white rounded-lg">Create</button>
            </div>
          </Modal>
        )}
      </AnimatePresence>

      {/* ── Excel Import Modal ── */}
      <AnimatePresence>
        {showExcelImport && (
          <motion.div initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
            <motion.div initial={{scale:0.95}} animate={{scale:1}} exit={{scale:0.95}}
              className="bg-[#202c33] rounded-xl w-full max-w-2xl shadow-2xl border border-[#2a3942] max-h-[85vh] flex flex-col">
              <div className="flex items-center justify-between p-4 border-b border-[#2a3942]">
                <div className="flex items-center gap-2"><FileSpreadsheet className="w-5 h-5 text-[#00a884]"/>
                  <h2 className="text-lg font-semibold text-[#e9edef]">{importStep==='info'?'Import from CSV':importStep==='validating'?'Validating...':`Preview — ${excelPreview.length} items`}</h2>
                </div>
                <button onClick={() => { setShowExcelImport(false); setExcelPreview([]); setImportStep('info'); }} className="p-1 text-[#8696a0] hover:text-[#e9edef]"><X className="w-5 h-5"/></button>
              </div>

              {importStep === 'info' && (
                <div className="p-5 space-y-4">
                  <p className="text-sm text-[#d1d7db]">Upload a CSV file. Items will be auto-assigned to categories based on the "category" column.</p>
                  <div className="bg-[#182229] rounded-lg p-4 border border-[#2a3942]">
                    <p className="text-xs text-[#00a884] font-semibold mb-2">REQUIRED: name, price</p>
                    {category === 'restaurant' ? (
                      <>
                        <p className="text-xs text-[#8696a0]">OPTIONAL: category, is_vegetarian (true/false), is_spicy (true/false), description</p>
                        <pre className="text-xs text-[#d1d7db] font-mono mt-3 overflow-x-auto">{`name,price,category,is_vegetarian,is_spicy,description\nPaneer Tikka,220,Starters,true,false,Grilled cottage cheese\nChicken Biryani,280,Main Course,false,true,Hyderabadi style`}</pre>
                      </>
                    ) : (
                      <>
                        <p className="text-xs text-[#8696a0]">OPTIONAL: category, unit, stock, description</p>
                        <pre className="text-xs text-[#d1d7db] font-mono mt-3 overflow-x-auto">{`name,price,unit,stock,category\nBananas,8,piece,200,Fruits\nRice,90,kg,60,Grains`}</pre>
                      </>
                    )}
                  </div>
                  {excelError && <div className="p-3 bg-red-900/30 border border-red-800 text-red-400 text-sm rounded">{excelError}</div>}
                  <div className="flex justify-center pt-2">
                    <button onClick={() => fileInputRef.current?.click()} className="px-6 py-3 bg-[#00a884] text-white rounded-xl flex items-center gap-2">
                      <FileSpreadsheet className="w-5 h-5"/> Upload CSV File
                    </button>
                  </div>
                </div>
              )}

              {importStep === 'validating' && (
                <div className="p-8 flex flex-col items-center min-h-[250px]">
                  <motion.div initial={{scale:0}} animate={{scale:1}} transition={{type:'spring'}} className="w-14 h-14 bg-[#00a884]/20 rounded-full flex items-center justify-center mb-5">
                    <FileSpreadsheet className="w-7 h-7 text-[#00a884]"/>
                  </motion.div>
                  <div className="w-full max-w-xs space-y-3">
                    {validationChecks.map((c,i) => (
                      <motion.div key={i} initial={{opacity:0,x:-20}} animate={{opacity:1,x:0}} transition={{delay:i*0.15}} className="flex items-center gap-3">
                        <div className={`w-5 h-5 rounded-full flex items-center justify-center ${c.done?'bg-[#00a884]':'bg-[#2a3942]'}`}>
                          {c.done ? <Check className="w-3 h-3 text-white"/> : <div className="w-2 h-2 bg-[#8696a0] rounded-full animate-pulse"/>}
                        </div>
                        <span className={`text-sm ${c.done?'text-[#e9edef]':'text-[#8696a0]'}`}>{c.label}</span>
                      </motion.div>
                    ))}
                  </div>
                </div>
              )}

              {importStep === 'preview' && (
                <>
                  <div className="flex-1 overflow-auto p-4">
                    <table className="w-full text-sm">
                      <thead><tr className="text-left text-[#8696a0] border-b border-[#2a3942]">
                        <th className="py-2 pr-3">#</th><th className="py-2 pr-3">Name</th><th className="py-2 pr-3">₹</th>
                        {category === 'restaurant' ? (
                          <><th className="py-2 pr-3">Veg</th><th className="py-2 pr-3">Spicy</th></>
                        ) : (
                          <><th className="py-2 pr-3">Unit</th><th className="py-2 pr-3">Stock</th></>
                        )}
                        <th className="py-2 pr-3">Category</th>
                      </tr></thead>
                      <tbody>
                        {excelPreview.map((r,i) => (
                          <tr key={i} className="border-b border-[#2a3942]/50">
                            <td className="py-2 pr-3 text-[#667781]">{i+1}</td>
                            <td className="py-2 pr-3 text-[#e9edef]">{r.name}</td>
                            <td className="py-2 pr-3 text-[#00a884]">₹{r.price}</td>
                            {category === 'restaurant' ? (
                              <><td className="py-2 pr-3">{r.is_vegetarian ? '🥬 Yes' : 'No'}</td><td className="py-2 pr-3">{r.is_spicy ? '🌶️ Yes' : 'No'}</td></>
                            ) : (
                              <><td className="py-2 pr-3">{r.unit}</td><td className="py-2 pr-3">{r.stock}</td></>
                            )}
                            <td className="py-2 pr-3 text-[#8696a0]">{r.category}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="p-4 border-t border-[#2a3942] flex justify-between">
                    <button onClick={() => { setImportStep('info'); setExcelPreview([]); }} className="px-4 py-2 text-sm text-[#8696a0]">← Back</button>
                    <button onClick={handleBulkImport} disabled={importing} className="px-6 py-2 text-sm bg-[#00a884] text-white rounded-lg flex items-center gap-2">
                      <Check className="w-4 h-4"/> {importing ? 'Importing...' : `Import ${excelPreview.length} Items`}
                    </button>
                  </div>
                </>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// ── Shared Components ──

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <motion.div initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
      <motion.div initial={{scale:0.95}} animate={{scale:1}} exit={{scale:0.95}} className="bg-[#202c33] rounded-xl w-full max-w-md shadow-2xl border border-[#2a3942] max-h-[80vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b border-[#2a3942]">
          <h2 className="text-lg font-semibold text-[#e9edef]">{title}</h2>
          <button onClick={onClose} className="p-1 text-[#8696a0] hover:text-[#e9edef]"><X className="w-5 h-5"/></button>
        </div>
        <div className="p-4">{children}</div>
      </motion.div>
    </motion.div>
  );
}

function Inp({ label, value, onChange, type='text', placeholder='' }: any) {
  return (
    <div className="mb-3">
      <label className="text-xs text-[#8696a0] mb-1 block">{label}</label>
      <input type={type} value={value||''} onChange={e => onChange(type==='number'?parseFloat(e.target.value)||0:e.target.value)}
        placeholder={placeholder} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#00a884]"/>
    </div>
  );
}

function ItemForm({ category, form, set, categories }: { category: string; form: any; set: (k:string,v:any) => void; categories: any[] }) {
  const catOptions = categories.filter(c => typeof c.id === 'number').map(c => c.name);

  if (category === 'grocery') return (<>
    <Inp label="Product Name" value={form.name} onChange={(v:string) => set('name',v)} placeholder="e.g. Basmati Rice"/>
    <div className="mb-3">
      <label className="text-xs text-[#8696a0] mb-1 block">Category</label>
      {catOptions.length > 0 ? (
        <select value={form.category_name||''} onChange={e => set('category_name',e.target.value)}
          className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#00a884]">
          <option value="">Select category...</option>
          {catOptions.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
      ) : (
        <Inp label="" value={form.category_name} onChange={(v:string) => set('category_name',v)} placeholder="e.g. Fruits"/>
      )}
    </div>
    <div className="grid grid-cols-2 gap-3">
      <Inp label="Price (₹)" value={form.price} onChange={(v:number) => set('price',v)} type="number"/>
      <div className="mb-3"><label className="text-xs text-[#8696a0] mb-1 block">Unit</label>
        <select value={form.unit||'piece'} onChange={e => set('unit',e.target.value)}
          className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#00a884]">
          <option value="piece">Piece</option><option value="kg">Kg</option><option value="litre">Litre</option>
          <option value="pack">Pack</option><option value="dozen">Dozen</option><option value="bottle">Bottle</option>
        </select></div>
    </div>
    <Inp label="Stock Quantity" value={form.stock_quantity} onChange={(v:number) => set('stock_quantity',v)} type="number"/>
    <Inp label="Description" value={form.description} onChange={(v:string) => set('description',v)}/>
  </>);

  if (category === 'restaurant') return (<>
    <Inp label="Item Name" value={form.name} onChange={(v:string) => set('name',v)} placeholder="e.g. Paneer Tikka"/>
    <div className="mb-3">
      <label className="text-xs text-[#8696a0] mb-1 block">Category</label>
      {catOptions.length > 0 ? (
        <select value={form.category_name||''} onChange={e => set('category_name',e.target.value)}
          className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#00a884]">
          <option value="">Select category...</option>
          {catOptions.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
      ) : (
        <Inp label="" value={form.category_name} onChange={(v:string) => set('category_name',v)} placeholder="e.g. Starters"/>
      )}
    </div>
    <Inp label="Price (₹)" value={form.price} onChange={(v:number) => set('price',v)} type="number"/>
    <div className="flex gap-4 mb-3">
      <label className="flex items-center gap-2 text-sm text-[#d1d7db]"><input type="checkbox" checked={form.is_vegetarian||false} onChange={e => set('is_vegetarian',e.target.checked)}/> Vegetarian</label>
      <label className="flex items-center gap-2 text-sm text-[#d1d7db]"><input type="checkbox" checked={form.is_spicy||false} onChange={e => set('is_spicy',e.target.checked)}/> Spicy</label>
    </div>
    <Inp label="Description" value={form.description} onChange={(v:string) => set('description',v)}/>
  </>);

  if (category === 'gym' && form._type === 'trainer') return (<>
    <Inp label="Trainer Name" value={form.name} onChange={(v:string) => set('name',v)}/>
    <Inp label="Specialization" value={form.specialization} onChange={(v:string) => set('specialization',v)} placeholder="e.g. Weight Training"/>
    <div className="grid grid-cols-2 gap-3">
      <Inp label="Experience (years)" value={form.experience_years} onChange={(v:number) => set('experience_years',v)} type="number"/>
      <Inp label="Rate (₹/hr)" value={form.hourly_rate} onChange={(v:number) => set('hourly_rate',v)} type="number"/>
    </div>
    <Inp label="Bio" value={form.bio} onChange={(v:string) => set('bio',v)}/>
  </>);

  // Gym plan
  return (<>
    <Inp label="Plan Name" value={form.name} onChange={(v:string) => set('name',v)} placeholder="e.g. Monthly Plan"/>
    <div className="grid grid-cols-2 gap-3">
      <Inp label="Duration (months)" value={form.duration_months} onChange={(v:number) => set('duration_months',v)} type="number"/>
      <Inp label="Price (₹)" value={form.price} onChange={(v:number) => set('price',v)} type="number"/>
    </div>
    <Inp label="Description" value={form.description} onChange={(v:string) => set('description',v)}/>
    <Inp label="Features" value={form.features} onChange={(v:string) => set('features',v)} placeholder="e.g. Full gym access, Locker room"/>
  </>);
}
