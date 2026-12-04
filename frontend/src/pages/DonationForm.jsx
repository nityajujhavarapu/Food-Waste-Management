import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, ImagePlus, LoaderCircle, Save, Trash2 } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { donationImageUrl, foodUnits, toLocalDateTimeInput } from "../utils/donations";

const now = new Date();
const defaultForm = {
  title: "",
  category: "",
  description: "",
  quantity_total: "",
  quantity_unit: "kg",
  prepared_at: toLocalDateTimeInput(now),
  expires_at: toLocalDateTimeInput(new Date(now.getTime() + 24 * 60 * 60 * 1000)),
  pickup_address: "",
  storage_requirements: "",
  dietary_type: "vegetarian",
  image_url: null,
  additional_instructions: "",
};

export default function DonationForm() {
  const { donationId } = useParams();
  const navigate = useNavigate();
  const editing = Boolean(donationId);
  const [form, setForm] = useState(defaultForm);
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState("");
  const [loading, setLoading] = useState(editing);
  const [loadFailed, setLoadFailed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!imageFile) {
      setImagePreview("");
      return undefined;
    }
    const preview = URL.createObjectURL(imageFile);
    setImagePreview(preview);
    return () => URL.revokeObjectURL(preview);
  }, [imageFile]);

  useEffect(() => {
    if (!editing) return;
    let active = true;
    api.get(`/donations/${donationId}`)
      .then(({ data }) => {
        if (!active) return;
        setForm({
          title: data.title,
          category: data.category,
          description: data.description || "",
          quantity_total: String(data.quantity_total),
          quantity_unit: data.quantity_unit,
          prepared_at: toLocalDateTimeInput(data.prepared_at),
          expires_at: toLocalDateTimeInput(data.expires_at),
          pickup_address: data.pickup_address,
          storage_requirements: data.storage_requirements || "",
          dietary_type: data.dietary_type,
          image_url: data.image_url,
          additional_instructions: data.additional_instructions || "",
        });
      })
      .catch((reason) => {
        if (active) {
          setError(getErrorMessage(reason));
          setLoadFailed(true);
        }
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [donationId, editing]);

  function change(key) {
    return (event) => setForm((current) => ({ ...current, [key]: event.target.value }));
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    const prepared = new Date(form.prepared_at);
    const expires = new Date(form.expires_at);
    if (Number.isNaN(prepared.getTime()) || Number.isNaN(expires.getTime())) {
      setError("Enter both preparation and expiry date and time.");
      return;
    }
    if (prepared.getTime() > Date.now()) {
      setError("Preparation time cannot be in the future.");
      return;
    }
    if (expires <= prepared || expires.getTime() <= Date.now()) {
      setError("Expiry must be after preparation and in the future.");
      return;
    }
    if (imageFile && imageFile.size > 5 * 1024 * 1024) {
      setError("Choose an image smaller than 5 MB.");
      return;
    }

    setSaving(true);
    try {
      let imageUrl = form.image_url;
      if (imageFile) {
        const upload = new FormData();
        upload.append("image", imageFile);
        const { data } = await api.post("/donations/images", upload);
        imageUrl = data.image_url;
      }
      const payload = {
        ...form,
        title: form.title.trim(),
        category: form.category.trim(),
        quantity_total: form.quantity_total,
        quantity_unit: form.quantity_unit.trim(),
        prepared_at: prepared.toISOString(),
        expires_at: expires.toISOString(),
        pickup_address: form.pickup_address.trim(),
        image_url: imageUrl,
      };
      const { data } = editing
        ? await api.patch(`/donations/${donationId}`, payload)
        : await api.post("/donations", payload);
      navigate(`/donations/${data.id}`, { state: { notice: editing ? "Donation listing updated." : "Your donation is live." } });
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  function removeImage() {
    setImageFile(null);
    setForm((current) => ({ ...current, image_url: null }));
  }

  if (loading) return <p className="py-12 text-center text-sm text-slate-500">Loading donation…</p>;
  if (loadFailed) return <div className="mx-auto max-w-3xl space-y-4"><Link to="/donations" className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-forest-700"><ArrowLeft size={16} />Back to donations</Link><p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p></div>;

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <Link to={editing ? `/donations/${donationId}` : "/donations"} className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-forest-700"><ArrowLeft size={16} />{editing ? "Back to donation" : "Back to donations"}</Link>
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-ink">{editing ? "Edit donation" : "List surplus food"}</h2>
        <p className="mt-1 text-sm text-slate-500">Share accurate food safety, quantity and pickup details with local organizations.</p>
      </div>
      <form onSubmit={submit} className="space-y-6 rounded-2xl border border-slate-100 bg-white p-5 shadow-card sm:p-7">
        <section>
          <h3 className="text-sm font-semibold text-ink">Food details</h3>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Food name" required value={form.title} onChange={change("title")} maxLength={160} placeholder="Fresh vegetable boxes" />
            <Field label="Food category" required value={form.category} onChange={change("category")} maxLength={80} placeholder="Produce, bakery, dairy…" />
            <label className="block text-sm font-medium text-slate-700 sm:col-span-2">Description<textarea required minLength={5} maxLength={3000} rows="3" value={form.description} onChange={change("description")} className="form-input mt-2 resize-y" placeholder="Describe the food, portion sizes and any important allergen details." /></label>
            <Field label="Total quantity" required type="number" min="0.001" max="100000" step="0.001" value={form.quantity_total} onChange={change("quantity_total")} placeholder="e.g. 12" />
            <label className="block text-sm font-medium text-slate-700">Quantity unit<input required list="food-units" maxLength={24} value={form.quantity_unit} onChange={change("quantity_unit")} className="form-input mt-2" placeholder="kg, litres, packets, meals…" /><datalist id="food-units">{foodUnits.map((unit) => <option key={unit} value={unit} />)}</datalist></label>
            <label className="block text-sm font-medium text-slate-700">Food classification<select required value={form.dietary_type} onChange={change("dietary_type")} className="form-input mt-2"><option value="vegetarian">Vegetarian</option><option value="non_vegetarian">Non-vegetarian</option></select></label>
          </div>
        </section>

        <section className="border-t border-slate-100 pt-5">
          <h3 className="text-sm font-semibold text-ink">Food safety and collection</h3>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Prepared date and time" required type="datetime-local" value={form.prepared_at} onChange={change("prepared_at")} />
            <Field label="Expiry date and time" required type="datetime-local" value={form.expires_at} onChange={change("expires_at")} />
            <Field label="Pickup location" required className="sm:col-span-2" value={form.pickup_address} onChange={change("pickup_address")} maxLength={300} placeholder="Street address and collection point" />
            <label className="block text-sm font-medium text-slate-700 sm:col-span-2">Storage requirements<textarea maxLength={1000} rows="2" value={form.storage_requirements} onChange={change("storage_requirements")} className="form-input mt-2 resize-y" placeholder="Keep refrigerated, store frozen, ambient…" /></label>
            <label className="block text-sm font-medium text-slate-700 sm:col-span-2">Additional pickup instructions<textarea maxLength={2000} rows="2" value={form.additional_instructions} onChange={change("additional_instructions")} className="form-input mt-2 resize-y" placeholder="Entrance details, contact on arrival, equipment needed…" /></label>
          </div>
        </section>

        <section className="border-t border-slate-100 pt-5">
          <h3 className="text-sm font-semibold text-ink">Food image <span className="font-normal text-slate-400">(optional)</span></h3>
          <div className="mt-3 flex flex-wrap items-center gap-4">
            {(imageFile || form.image_url) && <img src={imageFile ? imagePreview : donationImageUrl(form.image_url)} alt="Donation preview" className="h-24 w-32 rounded-xl object-cover" />}
            <label className="flex min-h-24 cursor-pointer items-center gap-3 rounded-xl border border-dashed border-slate-300 px-5 text-sm font-medium text-slate-600 hover:border-forest-400 hover:bg-forest-50/50"><ImagePlus size={19} className="text-forest-600" />Choose JPEG, PNG or WebP (max 5 MB)<input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={(event) => setImageFile(event.target.files?.[0] || null)} /></label>
            {(imageFile || form.image_url) && <button type="button" onClick={removeImage} className="inline-flex items-center gap-1 text-sm font-medium text-red-600 hover:text-red-700"><Trash2 size={15} />Remove image</button>}
          </div>
        </section>

        {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
        <div className="flex flex-col-reverse justify-end gap-3 border-t border-slate-100 pt-5 sm:flex-row">
          <Link to={editing ? `/donations/${donationId}` : "/donations"} className="rounded-xl border border-slate-200 px-4 py-2.5 text-center text-sm font-semibold text-slate-600 hover:bg-slate-50">Cancel</Link>
          <button disabled={saving} className="inline-flex items-center justify-center gap-2 rounded-xl bg-forest-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60">{saving ? <><LoaderCircle size={16} className="animate-spin" />Saving…</> : <><Save size={16} />{editing ? "Save changes" : "Publish donation"}</>}</button>
        </div>
      </form>
    </div>
  );
}

function Field({ label, className = "", ...props }) {
  return <label className={`block text-sm font-medium text-slate-700 ${className}`}>{label}<input className="form-input mt-2" {...props} /></label>;
}