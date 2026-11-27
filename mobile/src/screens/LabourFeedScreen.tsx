import { useCallback, useEffect, useState } from 'react';
import { View } from 'react-native';
import { Button, Card, Text, TextInput } from 'react-native-paper';
import { api, useApp } from '../providers/AppProvider';
import { Heading, Screen, State, styles } from '../components/ui';

type FeedPost = {
  id: number;
  post_type: string;
  title: string;
  body: string;
  city: string;
  trade: string;
  daily_wage: string | null;
  likes_count: number;
  liked_by_me: boolean;
  comments_count: number;
  author: { id: number; name: string; role: string; city: string; is_verified: boolean };
  connection?: { status: string; connection_id: number | null };
};

export function LabourFeedScreen({ embedded = false }: { embedded?: boolean }) {
  const { user } = useApp();
  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [city, setCity] = useState('');
  const [dailyWage, setDailyWage] = useState('');
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setError('');
    try {
      const rows = await api.get<FeedPost[]>('/jobs/network-feed/');
      setPosts(Array.isArray(rows) ? rows : []);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Labour feed could not be loaded.');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function publish() {
    if (!body.trim() || busy) return;
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const created = await api.request<FeedPost>('/jobs/network-feed/', {
        post_type: user?.role === 'CONTRACTOR' ? 'CREW_NEEDED' : 'AVAILABILITY',
        title: title.trim(),
        body: body.trim(),
        city: city.trim(),
        ...(dailyWage.trim() ? { daily_wage: dailyWage.trim() } : {}),
      });
      setPosts((c) => [created, ...c]);
      setTitle('');
      setBody('');
      setDailyWage('');
      setNotice('Post published.');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Post could not be published.');
    } finally {
      setBusy(false);
    }
  }

  async function toggleLike(post: FeedPost) {
    try {
      const res = await api.request<{ liked_by_me: boolean; likes_count: number }>(`/jobs/network-feed/${post.id}/react/`, {});
      setPosts((c) => c.map((p) => (p.id === post.id ? { ...p, liked_by_me: res.liked_by_me, likes_count: res.likes_count } : p)));
    } catch { /* ignore */ }
  }

  async function connectAuthor(authorId: number) {
    try {
      await api.request('/jobs/network-connections/', { recipient_id: authorId });
      setNotice('Connection request sent.');
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not send connection request.');
    }
  }

  async function quickBook(post: FeedPost) {
    try {
      await api.request(`/jobs/network-feed/${post.id}/quick-book/`, {});
      setNotice(`Booking request sent to ${post.author.name}.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not send booking request.');
    }
  }

  const content = (
    <View style={{ gap: 12 }}>
      {!embedded && <Heading title="Work & Labour Feed" subtitle="Post availability, crew requirements, connect & book" />}
      {error ? <Text style={{ color: '#b91c1c' }}>{error}</Text> : null}
      {notice ? <Text style={{ color: '#15803d' }}>{notice}</Text> : null}
      <Card mode="outlined">
        <Card.Title title={user?.role === 'CONTRACTOR' ? 'Post crew requirement' : 'Share availability or work update'} />
        <Card.Content style={{ gap: 8 }}>
          <TextInput label="Headline" value={title} onChangeText={setTitle} />
          <TextInput label="Details *" value={body} onChangeText={setBody} multiline />
          <TextInput label="City / Area" value={city} onChangeText={setCity} />
          <TextInput label="Daily wage (₹)" value={dailyWage} onChangeText={setDailyWage} keyboardType="numeric" />
          <Button mode="contained" disabled={busy || !body.trim()} onPress={() => void publish()} contentStyle={styles.control}>
            {busy ? 'Publishing...' : 'Post to feed'}
          </Button>
        </Card.Content>
      </Card>

      {posts.length ? posts.map((post) => (
        <Card key={post.id} mode="outlined">
          <Card.Title title={post.author.name} subtitle={[post.post_type.replaceAll('_', ' '), post.city || post.author.city].filter(Boolean).join(' · ')} />
          <Card.Content style={{ gap: 6 }}>
            {post.title ? <Text variant="titleMedium">{post.title}</Text> : null}
            <Text>{post.body}</Text>
            {post.daily_wage ? <Text style={{ fontWeight: '700' }}>₹{post.daily_wage} / day</Text> : null}
          </Card.Content>
          <Card.Actions>
            <Button onPress={() => void toggleLike(post)}>{post.liked_by_me ? 'Liked' : 'Like'} ({post.likes_count})</Button>
            {post.connection?.status === 'NONE' && (
              <Button onPress={() => void connectAuthor(post.author.id)}>Connect</Button>
            )}
            {user?.role === 'CONTRACTOR' && post.author.role === 'PAINTER' && (
              <Button mode="contained" onPress={() => void quickBook(post)}>Book</Button>
            )}
          </Card.Actions>
        </Card>
      )) : <State title="No feed posts yet" description="Share your availability or crew requirement above." />}
    </View>
  );

  return embedded ? content : <Screen>{content}</Screen>;
}
