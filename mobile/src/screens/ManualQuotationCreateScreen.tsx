import { useEffect, useMemo, useState } from 'react';
import { ScrollView, View } from 'react-native';
import { Button, Card, Chip, SegmentedButtons, Text, TextInput, useTheme } from 'react-native-paper';
import { router } from 'expo-router';
import { api } from '../providers/AppProvider';
import { Heading, Screen, State, styles } from '../components/ui';
import { SingleLineServiceQuickAdd } from '../components/SingleLineServiceQuickAdd';
import { buildManualQuotationPayload, validateManualQuotationDraft, type ManualQuotationDraft, type ManualQuotationLine } from '../core/manualQuotationDraft';
import {
  compareHeadingNames,
  CORE_HEADINGS,
  findCategoryByHeadingName,
  inferHeadingFromText,
  type HeadingCategory,
  type HeadingMasters,
  type HeadingProduct,
  type HeadingService,
  type HeadingUnit,
} from '../core/serviceHeadingResolver';
import { tokens } from '../theme';

type CustomerRow = { id: number; name: string; mobile?: string; connection_status?: string };
type PropertyRow = { id: number; customer: number | { id: number }; name?: string; property_name?: string; property_type?: string; city?: string };
type RateMemoryRow = {
  id: number;
  label: string;
  heading: string;
  area_tag?: string;
  quantity: string;
  unit_id?: number | null;
  unit_name: string;
  rate: string;
  paid_by?: 'OWNER' | 'TENANT' | 'SHARED';
  service_category?: number | null;
  paint_type?: number | null;
  service_type?: number | null;
};

const AREA_TAGS = ['General', 'Living Room', 'Bedroom', 'Kitchen', 'Bathroom', 'Balcony', 'Exterior'] as const;
const rows = <T,>(value: unknown): T[] => Array.isArray(value) ? value as T[] : value && typeof value === 'object' && Array.isArray((value as { results?: unknown }).results) ? (value as { results: T[] }).results : [];

export function ManualQuotationCreateScreen() {
  const theme = useTheme();
  const [layoutMode, setLayoutMode] = useState<'wizard' | 'quick'>('quick');
  const [step, setStep] = useState(0);
  const [customers, setCustomers] = useState<CustomerRow[]>([]);
  const [properties, setProperties] = useState<PropertyRow[]>([]);
  const [masters, setMasters] = useState<HeadingMasters>({ categories: [], paintTypes: [], services: [], units: [] });
  const [rateMemory, setRateMemory] = useState<{ communityLabel: string; propertyHistory: RateMemoryRow[]; communityRates: RateMemoryRow[] }>({
    communityLabel: '',
    propertyHistory: [],
    communityRates: [],
  });
  const [defaultAreaTag, setDefaultAreaTag] = useState<string>('General');
  const [defaultPaidBy, setDefaultPaidBy] = useState<'OWNER' | 'TENANT' | 'SHARED'>('OWNER');
  const [defaultOptional, setDefaultOptional] = useState(false);
  const [expandedDiscounts, setExpandedDiscounts] = useState<Record<number, boolean>>({});
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [draft, setDraft] = useState<ManualQuotationDraft>({
    customer: '',
    property: '',
    items: [{ description: '', quantity: '1', rate: '0', discountType: 'FIXED', discountValue: '0', paidBy: 'OWNER', isOptional: false }],
    discountMode: 'OVERALL',
    discountType: 'FIXED',
    discountValue: '0',
    gstMode: 'GST_EXTRA',
    gstPercentage: '18',
    groupByMode: 'TRADE',
    inspectionFeeCredit: '0',
    notes: '',
  });
  const propertyRows = useMemo(() => properties.filter(row => String(typeof row.customer === 'object' ? row.customer.id : row.customer) === draft.customer), [properties, draft.customer]);

  const loadOptions = () => {
    setBusy(true);
    setError('');
    return Promise.all([
      api.get<unknown>('/quotations/customers/', { include_saved: 1 }),
      api.get<unknown>('/quotations/properties/'),
      Promise.allSettled([
        api.get<unknown>('/quotations/service-categories/'),
        api.get<unknown>('/quotations/paint-types/'),
        api.get<unknown>('/quotations/service-types/'),
        api.get<unknown>('/quotations/units/'),
      ]),
    ])
      .then(([customerData, propertyData, [catRes, paintRes, serviceRes, unitRes]]) => {
        setCustomers(rows<CustomerRow>(customerData).filter(customer => customer.connection_status === 'CONNECTED'));
        setProperties(rows<PropertyRow>(propertyData));
        setMasters({
          categories: catRes.status === 'fulfilled' ? rows<HeadingCategory>(catRes.value) : [],
          paintTypes: paintRes.status === 'fulfilled' ? rows<HeadingProduct>(paintRes.value) : [],
          services: serviceRes.status === 'fulfilled' ? rows<HeadingService>(serviceRes.value) : [],
          units: unitRes.status === 'fulfilled' ? rows<HeadingUnit>(unitRes.value) : [],
        });
      })
      .catch(cause => setError(cause instanceof Error ? cause.message : 'Quotation options could not be loaded.'))
      .finally(() => setBusy(false));
  };

  useEffect(() => {
    void loadOptions();
  }, []);

  useEffect(() => {
    if (!draft.property) {
      setRateMemory({ communityLabel: '', propertyHistory: [], communityRates: [] });
      return;
    }
    let active = true;
    api
      .get<{ community_label?: string; property_history?: RateMemoryRow[]; community_rates?: RateMemoryRow[] }>(
        '/quotations/rate-memory/',
        { property_id: draft.property },
      )
      .then(data => {
        if (!active) return;
        setRateMemory({
          communityLabel: data.community_label || '',
          propertyHistory: data.property_history || [],
          communityRates: data.community_rates || [],
        });
      })
      .catch(() => {
        if (active) setRateMemory({ communityLabel: '', propertyHistory: [], communityRates: [] });
      });
    return () => { active = false; };
  }, [draft.property]);

  const changeLine = (index: number, key: keyof ManualQuotationLine, value: string) =>
    setDraft(current => ({
      ...current,
      items: current.items.map((item, i) => {
        if (i !== index) return item;
        const updated = { ...item, [key]: value };
        if (key === 'description' && !item.serviceCategory && !item.paintType) {
          const inferred = inferHeadingFromText(value);
          const category = findCategoryByHeadingName(masters.categories || [], inferred);
          updated.headingName = inferred;
          updated.serviceCategory = category ? String(category.id) : '';
        }
        return updated;
      }),
    }));

  const appendLines = (incoming: ManualQuotationLine[]) => {
    if (!incoming.length) return;
    setError('');
    const stamped = incoming.map(line => ({
      ...line,
      areaTag: line.areaTag || (defaultAreaTag === 'General' ? '' : defaultAreaTag),
      paidBy: line.paidBy || defaultPaidBy,
      isOptional: line.isOptional ?? defaultOptional,
      customerSelected: true,
    }));
    setDraft(current => {
      const hasOnlyBlankRow =
        current.items.length === 1 &&
        !current.items[0]?.description.trim() &&
        (current.items[0]?.rate || '0') === '0';
      return {
        ...current,
        items: hasOnlyBlankRow ? stamped : [...current.items, ...stamped],
      };
    });
  };

  const applyMemoryEntry = (entry: RateMemoryRow) => {
    const category = findCategoryByHeadingName(masters.categories || [], entry.heading);
    appendLines([
      {
        description: entry.label,
        quantity: entry.quantity || '1',
        rate: entry.rate || '0',
        unit: entry.unit_id ? String(entry.unit_id) : '',
        customUnit: entry.unit_name || 'Job',
        serviceCategory: entry.service_category ? String(entry.service_category) : category ? String(category.id) : '',
        headingName: entry.heading,
        paintType: entry.paint_type ? String(entry.paint_type) : '',
        serviceType: entry.service_type ? String(entry.service_type) : '',
        areaTag: entry.area_tag || (defaultAreaTag === 'General' ? '' : defaultAreaTag),
        paidBy: entry.paid_by || defaultPaidBy,
        isOptional: defaultOptional,
        customerSelected: true,
        discountType: 'FIXED',
        discountValue: '0',
      },
    ]);
  };

  const setLineHeading = (index: number, headingName: string) => {
    const category = findCategoryByHeadingName(masters.categories || [], headingName);
    setDraft(current => ({
      ...current,
      items: current.items.map((item, i) =>
        i === index ? { ...item, headingName, serviceCategory: category ? String(category.id) : '' } : item,
      ),
    }));
  };

  const groupedReviewSections = useMemo(() => {
    const byArea = draft.groupByMode === 'AREA';
    const groups = new Map<string, { heading: string; entries: { item: ManualQuotationLine; index: number }[] }>();
    draft.items.forEach((item, index) => {
      const heading = byArea
        ? (item.areaTag?.trim() || 'General')
        : (item.headingName || inferHeadingFromText(item.description));
      const key = heading.toLowerCase();
      if (!groups.has(key)) groups.set(key, { heading, entries: [] });
      groups.get(key)!.entries.push({ item, index });
    });
    return [...groups.values()].sort((a, b) => {
      if (!byArea) return compareHeadingNames(a.heading, b.heading);
      const aGen = a.heading.toLowerCase() === 'general';
      const bGen = b.heading.toLowerCase() === 'general';
      if (aGen !== bGen) return aGen ? 1 : -1;
      return a.heading.localeCompare(b.heading, undefined, { sensitivity: 'base' });
    });
  }, [draft.items, draft.groupByMode]);

  const create = async () => {
    const validation = validateManualQuotationDraft(draft);
    if (validation) { setError(validation); return; }
    setSaving(true); setError(''); setNotice('');
    try {
      const quotation = await api.request<{ id: number }>('/quotations/create/', buildManualQuotationPayload(draft));
      router.replace({ pathname: '/record/[module]/[id]', params: { module: 'quotations', id: String(quotation.id) } });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Draft could not be saved. Your entries are still here; retry when connected.');
      setNotice('');
    } finally { setSaving(false); }
  };

  const selectCustomer = (id: number) => setDraft(current => ({ ...current, customer: String(id), property: '' }));
  const next = () => {
    const invalid = step === 0 ? !draft.customer ? 'Choose a connected customer.' : !draft.property ? 'Choose a property for this quotation.' : '' : draft.items.some(item => !item.description.trim() || Number(item.quantity) <= 0 || Number(item.rate) < 0 || !Number.isFinite(Number(item.quantity)) || !Number.isFinite(Number(item.rate))) ? 'Complete each description, quantity and rate before continuing.' : '';
    if (invalid) { setError(invalid); return; }
    setError(''); setStep(value => Math.min(value + 1, 2));
  };

  const memoryChips = [
    ...rateMemory.propertyHistory.map(entry => ({ ...entry, sourceLabel: 'This flat' })),
    ...rateMemory.communityRates.map(entry => ({ ...entry, sourceLabel: rateMemory.communityLabel || 'Community' })),
  ].slice(0, 8);

  const renderCustomerPropertySection = () => (
    <>
      <Text variant="titleSmall">Connected customer</Text>
      {!customers.length && <State title="No connected customers" description="Connect with a customer in Bharath Apps before creating a quotation." />}
      {customers.map(customer => (
        <Card key={customer.id} mode={draft.customer === String(customer.id) ? 'contained' : 'outlined'} onPress={() => selectCustomer(customer.id)} accessibilityLabel={`Select ${customer.name}`}>
          <Card.Content style={{ paddingVertical: 10 }}>
            <Text variant="titleSmall">{customer.name}</Text>
            <Text variant="bodySmall">{customer.mobile || 'Connected customer'}</Text>
          </Card.Content>
        </Card>
      ))}
      {!!draft.customer && (
        <>
          <Text variant="titleSmall">Property</Text>
          {!propertyRows.length && <State title="No property for this customer" description="Create or connect a property before making a quotation." />}
          {propertyRows.map(property => (
            <Card key={property.id} mode={draft.property === String(property.id) ? 'contained' : 'outlined'} onPress={() => setDraft(current => ({ ...current, property: current.property === String(property.id) ? '' : String(property.id) }))}>
              <Card.Content style={{ paddingVertical: 8 }}>
                <Text>{property.name || property.property_name || property.property_type || `Property ${property.id}`}</Text>
                <Text variant="bodySmall">{property.city || ''}</Text>
              </Card.Content>
            </Card>
          ))}
        </>
      )}
    </>
  );

  const renderWorkLinesSection = () => (
    <>
      {!!memoryChips.length && (
        <Card mode="outlined" style={{ borderRadius: tokens.radius, borderColor: theme.colors.outlineVariant }}>
          <Card.Content style={{ gap: 6 }}>
            <Text variant="labelLarge" style={{ color: theme.colors.primary }}>Rate memory · 1-tap reuse</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
              {memoryChips.map((entry, idx) => (
                <Chip key={`${entry.id}-${idx}`} compact onPress={() => applyMemoryEntry(entry)}>
                  {entry.label} · ₹{entry.rate}/{entry.unit_name} ({entry.sourceLabel})
                </Chip>
              ))}
            </ScrollView>
          </Card.Content>
        </Card>
      )}

      <Card mode="outlined" style={{ borderRadius: tokens.radius, borderColor: theme.colors.outlineVariant }}>
        <Card.Content style={{ gap: 8 }}>
          <Text variant="labelLarge">Defaults for new items</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
            {AREA_TAGS.map(tag => (
              <Chip key={tag} compact selected={defaultAreaTag === tag} onPress={() => setDefaultAreaTag(tag)}>
                {tag}
              </Chip>
            ))}
          </ScrollView>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
            {([['OWNER', 'Owner'], ['TENANT', 'Tenant'], ['SHARED', '50/50']] as const).map(([val, lbl]) => (
              <Chip key={val} compact selected={defaultPaidBy === val} onPress={() => setDefaultPaidBy(val)}>{lbl}</Chip>
            ))}
            <Chip compact selected={defaultOptional} onPress={() => setDefaultOptional(v => !v)}>
              {defaultOptional ? 'Optional add-on' : 'Must-do item'}
            </Chip>
          </View>
        </Card.Content>
      </Card>

      <SingleLineServiceQuickAdd masters={masters} onAddLines={appendLines} />

      <SegmentedButtons
        value={draft.groupByMode === 'AREA' ? 'AREA' : 'TRADE'}
        onValueChange={val => setDraft(current => ({ ...current, groupByMode: val as 'TRADE' | 'AREA' }))}
        buttons={[
          { value: 'TRADE', label: 'Group by Trade' },
          { value: 'AREA', label: 'Group by Area' },
        ]}
      />

      {groupedReviewSections.map(section => (
        <View key={section.heading} style={{ gap: tokens.space.sm }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingTop: 4 }}>
            <Text variant="titleSmall" style={[styles.bold, { color: theme.colors.primary }]}>
              {section.heading} ({section.entries.length})
            </Text>
          </View>
          {section.entries.map(({ item, index }) => {
            const activeHeading = item.headingName || inferHeadingFromText(item.description);
            const activeArea = item.areaTag || 'General';
            return (
              <Card key={`${section.heading}-${index}`} mode="outlined">
                <Card.Content style={{ gap: 8 }}>
                  <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
                    <Text variant="titleSmall">Work line {index + 1}</Text>
                    {draft.items.length > 1 && (
                      <Button compact onPress={() => setDraft(current => ({ ...current, items: current.items.filter((_, i) => i !== index) }))}>
                        Remove
                      </Button>
                    )}
                  </View>
                  <TextInput mode="outlined" label="Work description" value={item.description} onChangeText={value => changeLine(index, 'description', value)} accessibilityLabel={`Work description line ${index + 1}`} />
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
                    {CORE_HEADINGS.map(heading => (
                      <Chip key={heading} compact selected={activeHeading.toLowerCase() === heading.toLowerCase()} onPress={() => setLineHeading(index, heading)}>
                        {heading}
                      </Chip>
                    ))}
                  </ScrollView>
                  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
                    {AREA_TAGS.map(tag => (
                      <Chip
                        key={tag}
                        compact
                        mode="outlined"
                        selected={activeArea.toLowerCase() === tag.toLowerCase()}
                        onPress={() => changeLine(index, 'areaTag', tag === 'General' ? '' : tag)}
                      >
                        {tag}
                      </Chip>
                    ))}
                  </ScrollView>
                  <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
                    {([['OWNER', 'Owner'], ['TENANT', 'Tenant'], ['SHARED', '50/50']] as const).map(([val, lbl]) => (
                      <Chip
                        key={val}
                        compact
                        selected={(item.paidBy || 'OWNER') === val}
                        onPress={() => setDraft(current => ({ ...current, items: current.items.map((row, i) => i === index ? { ...row, paidBy: val } : row) }))}
                      >
                        {lbl}
                      </Chip>
                    ))}
                    <Chip
                      compact
                      selected={Boolean(item.isOptional)}
                      onPress={() => setDraft(current => ({ ...current, items: current.items.map((row, i) => i === index ? { ...row, isOptional: !row.isOptional, customerSelected: true } : row) }))}
                    >
                      {item.isOptional ? 'Optional' : 'Must-Do'}
                    </Chip>
                  </View>
                  <View style={{ flexDirection: 'row', gap: 8 }}>
                    <TextInput mode="outlined" label={`Quantity${item.customUnit ? ` (${item.customUnit})` : ''}`} keyboardType="decimal-pad" value={item.quantity} onChangeText={value => changeLine(index, 'quantity', value)} style={{ flex: 1 }} accessibilityLabel={`Quantity line ${index + 1}`} />
                    <TextInput mode="outlined" label="Rate (₹)" keyboardType="decimal-pad" value={item.rate} onChangeText={value => changeLine(index, 'rate', value)} style={{ flex: 1 }} accessibilityLabel={`Rate line ${index + 1}`} />
                  </View>
                  {(() => {
                    const hasDiscount = Number(item.discountValue || 0) > 0;
                    const discountOpen = Boolean(expandedDiscounts[index]) || hasDiscount;
                    return (
                      <>
                        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
                          <Chip
                            compact
                            selected={discountOpen}
                            onPress={() => setExpandedDiscounts(curr => ({ ...curr, [index]: !curr[index] }))}
                          >
                            {hasDiscount
                              ? `Discount: ${item.discountType === 'PERCENTAGE' ? `${item.discountValue}%` : `₹${item.discountValue}`}`
                              : discountOpen ? 'Hide line discount' : '+ Line discount'}
                          </Chip>
                          <Text variant="labelLarge" style={styles.bold}>
                            ₹{(Math.max(0, Number(item.quantity || 0) * Number(item.rate || 0))).toLocaleString('en-IN', { maximumFractionDigits: 2 })}
                          </Text>
                        </View>
                        {discountOpen && (
                          <>
                            <View style={{ flexDirection: 'row', gap: 8 }}>
                              <Button mode={(item.discountType || 'FIXED') === 'FIXED' ? 'contained-tonal' : 'outlined'} onPress={() => setDraft(current => ({ ...current, items: current.items.map((row, i) => i === index ? { ...row, discountType: 'FIXED' } : row) }))}>Fixed</Button>
                              <Button mode={item.discountType === 'PERCENTAGE' ? 'contained-tonal' : 'outlined'} onPress={() => setDraft(current => ({ ...current, items: current.items.map((row, i) => i === index ? { ...row, discountType: 'PERCENTAGE' } : row) }))}>Percentage</Button>
                            </View>
                            <TextInput mode="outlined" label={(item.discountType || 'FIXED') === 'FIXED' ? 'Line discount amount (₹)' : 'Line discount percentage'} keyboardType="decimal-pad" value={item.discountValue || '0'} onChangeText={value => changeLine(index, 'discountValue', value)} accessibilityLabel={`Line discount line ${index + 1}`} />
                          </>
                        )}
                      </>
                    );
                  })()}
                </Card.Content>
              </Card>
            );
          })}
        </View>
      ))}
      <Button mode="outlined" icon="plus" onPress={() => setDraft(current => ({ ...current, items: [...current.items, { description: '', quantity: '1', rate: '0', discountType: 'FIXED', discountValue: '0', areaTag: defaultAreaTag === 'General' ? '' : defaultAreaTag, paidBy: defaultPaidBy, isOptional: defaultOptional }] }))} contentStyle={styles.control}>Add work line</Button>
    </>
  );

  const renderPricingSaveSection = () => (
    <>
      <Card mode="outlined" style={{ borderRadius: tokens.radius, borderColor: theme.colors.outlineVariant }}>
        <Card.Content style={{ gap: 6 }}>
          <Text variant="titleSmall" style={styles.bold}>
            {draft.groupByMode === 'AREA' ? 'Grouped Room / Area Summary' : 'Grouped Trade Summary'}
          </Text>
          {groupedReviewSections.map(section => (
            <View key={`review-${section.heading}`} style={{ gap: 2, paddingTop: 4, borderTopWidth: 1, borderColor: theme.colors.outlineVariant }}>
              <Text variant="labelLarge" style={{ color: theme.colors.primary }}>{section.heading} ({section.entries.length})</Text>
              {section.entries.map(({ item, index }) => (
                <Text key={`review-item-${index}`} variant="bodySmall">
                  • {item.description || `Work line ${index + 1}`} · {item.quantity} {item.customUnit || 'Job'} @ ₹{item.rate}
                  {item.isOptional ? ' · Optional' : ''}
                  {item.paidBy === 'TENANT' ? ' · Tenant' : item.paidBy === 'SHARED' ? ' · 50/50' : ''}
                </Text>
              ))}
            </View>
          ))}
        </Card.Content>
      </Card>
      <Text variant="titleSmall">Inspection fee credit (₹)</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
        <TextInput
          mode="outlined"
          label="Credit waived on approval (₹)"
          keyboardType="decimal-pad"
          value={draft.inspectionFeeCredit || '0'}
          onChangeText={value => setDraft(current => ({ ...current, inspectionFeeCredit: value }))}
          style={{ flex: 1 }}
          accessibilityLabel="Inspection fee credit"
        />
        <Button compact mode="outlined" onPress={() => setDraft(current => ({ ...current, inspectionFeeCredit: '300' }))}>₹300</Button>
        <Button compact mode="outlined" onPress={() => setDraft(current => ({ ...current, inspectionFeeCredit: '500' }))}>₹500</Button>
      </View>
      <Text variant="bodySmall">Choose the existing discount and GST policies. Final totals are calculated and returned by the server when you save.</Text>
      <Text variant="titleSmall">Discount application</Text><View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>{(['OVERALL', 'LINE', 'BOTH'] as const).map(value => <Button key={value} mode={draft.discountMode === value ? 'contained-tonal' : 'outlined'} onPress={() => setDraft(current => ({ ...current, discountMode: value }))}>{value === 'OVERALL' ? 'Overall' : value === 'LINE' ? 'Per line' : 'Line + overall'}</Button>)}</View>
      <Text variant="titleSmall">Discount type</Text><View style={{ flexDirection: 'row', gap: 8 }}><Button mode={draft.discountType === 'FIXED' ? 'contained-tonal' : 'outlined'} onPress={() => setDraft(current => ({ ...current, discountType: 'FIXED' }))}>Fixed amount</Button><Button mode={draft.discountType === 'PERCENTAGE' ? 'contained-tonal' : 'outlined'} onPress={() => setDraft(current => ({ ...current, discountType: 'PERCENTAGE' }))}>Percentage</Button></View>
      <TextInput mode="outlined" label={draft.discountType === 'FIXED' ? 'Discount amount (₹)' : 'Discount percentage'} keyboardType="decimal-pad" value={draft.discountValue} onChangeText={value => setDraft(current => ({ ...current, discountValue: value }))} accessibilityLabel="Discount value" />
      <Text variant="titleSmall">GST</Text><View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>{(['GST_EXTRA', 'GST_INCLUDED', 'NO_GST'] as const).map(value => <Button key={value} mode={draft.gstMode === value ? 'contained-tonal' : 'outlined'} onPress={() => setDraft(current => ({ ...current, gstMode: value }))}>{value === 'GST_EXTRA' ? 'Extra' : value === 'GST_INCLUDED' ? 'Included' : 'No GST'}</Button>)}</View>
      {draft.gstMode !== 'NO_GST' && <TextInput mode="outlined" label="GST percentage" keyboardType="decimal-pad" value={draft.gstPercentage} onChangeText={value => setDraft(current => ({ ...current, gstPercentage: value }))} accessibilityLabel="GST percentage" />}
      <TextInput mode="outlined" label="Remarks (optional)" value={draft.notes} onChangeText={value => setDraft(current => ({ ...current, notes: value }))} multiline accessibilityLabel="Quotation remarks" />
      {!!notice && <Text accessibilityLiveRegion="polite">{notice}</Text>}
      <Button mode="contained" icon="content-save-outline" loading={saving} disabled={saving || !!validateManualQuotationDraft(draft)} onPress={() => void create()} contentStyle={styles.control}>Save draft</Button>
    </>
  );

  return (
    <Screen scroll={false}>
      <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={[styles.content, { paddingBottom: tokens.space.xxl }]}>
        <Heading title="New quotation" subtitle="Create property maintenance quotes in Quick Pad (1-screen) or 3-step wizard mode." />
        <SegmentedButtons
          value={layoutMode}
          onValueChange={val => setLayoutMode(val as 'wizard' | 'quick')}
          buttons={[
            { value: 'quick', label: '1-Screen Quick Pad' },
            { value: 'wizard', label: '3-Step Wizard' },
          ]}
        />
        {layoutMode === 'wizard' && (
          <Text variant="labelLarge" style={{ color: theme.colors.primary }}>
            STEP {step + 1} OF 3 · {['Customer & property', 'Work details', 'Pricing & save'][step]}
          </Text>
        )}
        {!!error && <State title="Quotation needs attention" description={error} action="Retry" onAction={() => { void loadOptions(); }} />}
        {busy ? (
          <State title="Loading quotation options" description="Fetching your connected customers and properties." />
        ) : layoutMode === 'quick' ? (
          <>
            {renderCustomerPropertySection()}
            {renderWorkLinesSection()}
            {renderPricingSaveSection()}
          </>
        ) : step === 0 ? (
          renderCustomerPropertySection()
        ) : step === 1 ? (
          renderWorkLinesSection()
        ) : (
          renderPricingSaveSection()
        )}
        {layoutMode === 'wizard' && (
          <View style={{ flexDirection: 'row', gap: 8 }}>
            <Button mode="outlined" disabled={busy || saving || step === 0} onPress={() => { setError(''); setStep(value => Math.max(0, value - 1)); }} contentStyle={[styles.control, { flex: 1 }]}>Back</Button>
            {step < 2 && <Button mode="contained" disabled={busy || saving || (step === 0 && (!draft.customer || !draft.property))} onPress={next} contentStyle={[styles.control, { flex: 1 }]}>Continue</Button>}
          </View>
        )}
      </ScrollView>
    </Screen>
  );
}
