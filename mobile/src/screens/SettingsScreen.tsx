import { useEffect, useState } from 'react';
import { Share } from 'react-native';
import { Button, Chip, SegmentedButtons, Text, useTheme } from 'react-native-paper';
import { DemoLabel, Heading, Screen, Section, State, styles } from '../components/ui';
import { api, useApp } from '../providers/AppProvider';

type ProfileCardSummary = {
  bharath_id?: string;
  profile_url?: string;
  verified?: boolean;
};

export function SettingsScreen() {
  const { user, demo, themeMode, setThemeMode, logout } = useApp();
  const theme = useTheme();
  const [card, setCard] = useState<ProfileCardSummary | null>(null);

  useEffect(() => {
    if (demo || !user || !['CONTRACTOR', 'PAINTER'].includes(user.role)) return;
    let active = true;
    api
      .get<ProfileCardSummary>('/accounts/profile-card/')
      .then((res: ProfileCardSummary) => {
        if (active) setCard(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [demo, user]);

  async function sharePublicProfile() {
    if (!card?.bharath_id) return;
    const message = card.profile_url
      ? `Bharath Profile ID: ${card.bharath_id}\n${card.profile_url}`
      : `Bharath Profile ID: ${card.bharath_id}`;
    await Share.share({ message, url: card.profile_url });
  }

  return (
    <Screen>
      <DemoLabel />
      <Heading title="Settings" subtitle="Make your workspace feel like yours." />
      <Section title="Appearance">
        <SegmentedButtons
          value={themeMode}
          onValueChange={(value) => setThemeMode(value as 'system' | 'light' | 'dark')}
          buttons={[
            { value: 'system', label: 'System' },
            { value: 'light', label: 'Light' },
            { value: 'dark', label: 'Dark' },
          ]}
        />
        <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
          Applies to this session. System mode follows your phone.
        </Text>
      </Section>
      <Section title="Your account">
        <State
          title={demo ? 'Demo contractor' : user?.display_name || user?.first_name || 'Contractor'}
          description={demo ? 'Sample data only. No changes are sent to your account.' : `${user?.mobile || ''} · ${user?.verification_status.replaceAll('_', ' ')}`}
        />
        {card?.bharath_id ? (
          <Section title="Public Profile ID">
            <Chip icon="card-account-details-outline" style={{ alignSelf: 'flex-start' }}>
              Profile ID: {card.bharath_id}
            </Chip>
            {card.profile_url ? (
              <Text variant="bodySmall" selectable style={{ color: theme.colors.primary }}>
                {card.profile_url}
              </Text>
            ) : null}
            <Button mode="contained-tonal" icon="share-variant-outline" contentStyle={styles.control} onPress={() => void sharePublicProfile()}>
              Share Public Profile
            </Button>
          </Section>
        ) : null}
        <Button mode="outlined" icon="logout" contentStyle={styles.control} onPress={() => void logout()}>
          {demo ? 'Exit demo' : 'Sign out'}
        </Button>
      </Section>
      <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
        Bharath Apps · Mobile foundation 0.1.0
      </Text>
    </Screen>
  );
}
