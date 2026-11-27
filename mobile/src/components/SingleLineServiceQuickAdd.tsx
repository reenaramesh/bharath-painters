import { useMemo, useState } from 'react';
import { ScrollView, View } from 'react-native';
import { Button, Card, Chip, SegmentedButtons, Switch, Text, TextInput, useTheme } from 'react-native-paper';
import { tokens } from '../theme';
import {
  buildSingleLineSuggestions,
  CORE_HEADINGS,
  findCategoryByHeadingName,
  resolveSingleLineHeading,
  type HeadingMasters,
  type SingleLineSuggestion,
} from '../core/serviceHeadingResolver';
import {
  buildMobileLineFromService,
  expandTurnkeyPack,
  parseBatchServiceLines,
  PROPERTY_TURNKEY_PACKS,
} from '../core/batchServiceParser';
import type { ManualQuotationLine } from '../core/manualQuotationDraft';

type Props = {
  masters: HeadingMasters;
  onAddLines: (lines: ManualQuotationLine[]) => void;
};

type QuickMode = 'single' | 'batch' | 'packs';

export function SingleLineServiceQuickAdd({ masters, onAddLines }: Props) {
  const theme = useTheme();
  const [mode, setMode] = useState<QuickMode>('single');
  const [query, setQuery] = useState('');
  const [quantity, setQuantity] = useState('1');
  const [rate, setRate] = useState('');
  const [unitName, setUnitName] = useState('');
  const [headingOverride, setHeadingOverride] = useState('');
  const [selectedSuggestion, setSelectedSuggestion] = useState<SingleLineSuggestion | null>(null);
  const [saveToMaster, setSaveToMaster] = useState(false);
  const [batchText, setBatchText] = useState('');
  const [batchHeadingOverrides, setBatchHeadingOverrides] = useState<Record<number, string>>({});

  const suggestions = useMemo(() => buildSingleLineSuggestions(masters), [masters]);
  const units = masters.units || [];

  const resolved = useMemo(
    () => resolveSingleLineHeading(query, masters),
    [query, masters],
  );
  const activeHeading = headingOverride || selectedSuggestion?.headingName || resolved.headingName || 'Basic Repair';
  const activeUnitName =
    unitName ||
    selectedSuggestion?.defaultUnitName ||
    (activeHeading.toLowerCase().includes('paint') ? 'Sq ft' : 'Job');

  const filteredSuggestions = useMemo(() => {
    const clean = query.trim().toLowerCase();
    const list = clean
      ? suggestions.filter(
          entry =>
            entry.label.toLowerCase().includes(clean) ||
            entry.headingName.toLowerCase().includes(clean),
        )
      : suggestions;
    return list.slice(0, 6);
  }, [query, suggestions]);

  const parsedBatch = useMemo(
    () =>
      parseBatchServiceLines(batchText, masters).map((line, idx) => {
        const override = batchHeadingOverrides[idx];
        if (!override) return line;
        const category = findCategoryByHeadingName(masters.categories || [], override);
        return {
          ...line,
          headingName: override,
          serviceCategory: category ? String(category.id) : '',
        };
      }),
    [batchText, masters, batchHeadingOverrides],
  );

  const pickSuggestion = (entry: SingleLineSuggestion) => {
    setSelectedSuggestion(entry);
    setQuery(entry.label);
    setHeadingOverride(entry.headingName);
    if (entry.defaultRate) setRate(entry.defaultRate);
    if (entry.defaultUnitName) setUnitName(entry.defaultUnitName);
    setSaveToMaster(false);
  };

  const handleAddSingle = () => {
    const cleanLabel = query.trim();
    if (!cleanLabel) return;
    const line = buildMobileLineFromService({
      label: cleanLabel,
      headingName: activeHeading,
      quantity,
      rate: rate || selectedSuggestion?.defaultRate || '0',
      unitName: activeUnitName,
      matchedSuggestion:
        selectedSuggestion && selectedSuggestion.label.toLowerCase() === cleanLabel.toLowerCase()
          ? selectedSuggestion
          : resolved.suggestion,
      masters,
      saveToMaster,
    });
    onAddLines([line]);
    setQuery('');
    setQuantity('1');
    setRate('');
    setUnitName('');
    setHeadingOverride('');
    setSelectedSuggestion(null);
    setSaveToMaster(false);
  };

  const handleAddBatch = () => {
    if (!parsedBatch.length) return;
    onAddLines(parsedBatch);
    setBatchText('');
    setBatchHeadingOverrides({});
  };

  const cycleBatchHeading = (index: number, currentHeading: string) => {
    const idx = CORE_HEADINGS.findIndex(entry => entry.toLowerCase() === currentHeading.toLowerCase());
    const nextHeading = CORE_HEADINGS[(idx + 1) % CORE_HEADINGS.length] || 'Painting';
    setBatchHeadingOverrides(current => ({ ...current, [index]: nextHeading }));
  };

  return (
    <Card mode="outlined" style={{ borderRadius: tokens.radius, borderColor: theme.colors.outlineVariant }}>
      <Card.Content style={{ gap: tokens.space.md }}>
        <View style={{ gap: 2 }}>
          <Text variant="titleSmall" style={{ fontWeight: '700' }}>Quick-add property services</Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            Type a single service, paste a WhatsApp list, or add a turnkey pack. Items settle automatically under Painting, Cleaning, Carpentry, Plumbing, or Basic Repair.
          </Text>
        </View>

        <SegmentedButtons
          value={mode}
          onValueChange={value => setMode(value as QuickMode)}
          buttons={[
            { value: 'single', label: 'Single line' },
            { value: 'batch', label: 'Batch paste' },
            { value: 'packs', label: 'Packs' },
          ]}
        />

        {mode === 'single' ? (
          <View style={{ gap: tokens.space.sm }}>
            <TextInput
              mode="outlined"
              label="Service or product (e.g. Tap replacement, Deep cleaning)"
              value={query}
              onChangeText={value => {
                setQuery(value);
                if (selectedSuggestion && selectedSuggestion.label.toLowerCase() !== value.trim().toLowerCase()) {
                  setSelectedSuggestion(null);
                }
              }}
              accessibilityLabel="Single-line service or product"
            />

            <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 6 }}>
              <Chip compact icon="tag-outline">
                Heading: {activeHeading}
              </Chip>
              <Text variant="labelSmall" style={{ color: theme.colors.onSurfaceVariant }}>
                {resolved.matchedFromMaster || selectedSuggestion ? 'Matched master service' : 'Auto-classified'}
              </Text>
            </View>

            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
              {CORE_HEADINGS.map(heading => (
                <Chip
                  key={heading}
                  compact
                  selected={activeHeading.toLowerCase() === heading.toLowerCase()}
                  onPress={() => setHeadingOverride(heading)}
                >
                  {heading}
                </Chip>
              ))}
            </ScrollView>

            {filteredSuggestions.length > 0 && (
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
                {filteredSuggestions.map(entry => (
                  <Chip
                    key={`${entry.kind}:${entry.id}`}
                    compact
                    mode="outlined"
                    selected={selectedSuggestion?.id === entry.id && selectedSuggestion?.kind === entry.kind}
                    onPress={() => pickSuggestion(entry)}
                  >
                    {entry.label} · {entry.headingName}
                  </Chip>
                ))}
              </ScrollView>
            )}

            <View style={{ flexDirection: 'row', gap: 8 }}>
              <TextInput
                mode="outlined"
                label="Quantity"
                keyboardType="decimal-pad"
                value={quantity}
                onChangeText={setQuantity}
                style={{ flex: 1 }}
                accessibilityLabel="Quick-add quantity"
              />
              <TextInput
                mode="outlined"
                label="Rate (₹)"
                keyboardType="decimal-pad"
                value={rate}
                onChangeText={setRate}
                style={{ flex: 1 }}
                accessibilityLabel="Quick-add rate"
              />
            </View>

            {units.length > 0 && (
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
                {units.slice(0, 8).map(unit => (
                  <Chip
                    key={unit.id}
                    compact
                    selected={activeUnitName.toLowerCase() === unit.name.toLowerCase()}
                    onPress={() => setUnitName(unit.name)}
                  >
                    {unit.name}
                  </Chip>
                ))}
              </ScrollView>
            )}

            {!selectedSuggestion?.paintTypeId && !!query.trim() && (
              <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  Save to Service Master for future quotes
                </Text>
                <Switch value={saveToMaster} onValueChange={setSaveToMaster} />
              </View>
            )}

            <Button
              mode="contained"
              icon="plus"
              disabled={!query.trim()}
              onPress={handleAddSingle}
              contentStyle={{ minHeight: tokens.control }}
            >
              Add to {activeHeading}
            </Button>
          </View>
        ) : mode === 'batch' ? (
          <View style={{ gap: tokens.space.sm }}>
            <TextInput
              mode="outlined"
              multiline
              numberOfLines={4}
              label="Paste services (one per line)"
              placeholder={'1. Interior Emulsion Painting 600 sqft @ 22\n2 bathroom tap leaks @ 450\nDeep home cleaning = 3500'}
              value={batchText}
              onChangeText={setBatchText}
              accessibilityLabel="Batch paste services"
            />
            {parsedBatch.length > 0 && (
              <View style={{ gap: 6 }}>
                <Text variant="labelMedium" style={{ color: theme.colors.primary }}>
                  Preview ({parsedBatch.length} item{parsedBatch.length === 1 ? '' : 's'} — tap heading chip to change)
                </Text>
                {parsedBatch.map((line, index) => (
                  <View
                    key={`${line.description}-${index}`}
                    style={{
                      flexDirection: 'row',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 8,
                      paddingVertical: 4,
                      borderBottomWidth: 1,
                      borderColor: theme.colors.outlineVariant,
                    }}
                  >
                    <View style={{ flex: 1 }}>
                      <Text variant="bodyMedium">{line.description}</Text>
                      <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                        {line.quantity} {line.customUnit || 'Job'} · ₹{line.rate}
                      </Text>
                    </View>
                    <Chip compact onPress={() => cycleBatchHeading(index, line.headingName || 'Basic Repair')}>
                      {line.headingName || 'Basic Repair'}
                    </Chip>
                  </View>
                ))}
              </View>
            )}
            <Button
              mode="contained"
              icon="playlist-plus"
              disabled={!parsedBatch.length}
              onPress={handleAddBatch}
              contentStyle={{ minHeight: tokens.control }}
            >
              Add {parsedBatch.length || ''} parsed service{parsedBatch.length === 1 ? '' : 's'}
            </Button>
          </View>
        ) : (
          <View style={{ gap: tokens.space.sm }}>
            {PROPERTY_TURNKEY_PACKS.map(pack => (
              <Card key={pack.id} mode="outlined" style={{ borderColor: theme.colors.outlineVariant }}>
                <Card.Content style={{ gap: 6 }}>
                  <Text variant="titleSmall" style={{ fontWeight: '700' }}>{pack.title}</Text>
                  <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>{pack.subtitle}</Text>
                  <Button
                    mode="contained-tonal"
                    icon="briefcase-plus-outline"
                    onPress={() => onAddLines(expandTurnkeyPack(pack.id, masters))}
                  >
                    Add {pack.items.length} pack items
                  </Button>
                </Card.Content>
              </Card>
            ))}
          </View>
        )}
      </Card.Content>
    </Card>
  );
}
