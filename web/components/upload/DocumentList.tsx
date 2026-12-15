'use client';

import { useSupabase } from '@/lib/supabase-provider';
import { useUser } from '@supabase/auth-helpers-react';
import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';
import { cn, formatDate, getStatusColor } from '@/lib/utils';
import { Loader2, FileText, Trash2, ChevronRight } from 'lucide-react';
import Link from 'next/link';

interface Document {
  id: string;
  title: string;
  page_count: number | null;
  status: string;
  created_at: string;
}

export function DocumentList() {
  const supabase = useSupabase();
  const { user } = useUser();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    fetchDocuments();
  }, [user, supabase]);

  const fetchDocuments = async () => {
    setLoading(true);
    const { data, error } = await supabase
      .from('documents')
      .select('id, title, page_count, status, created_at')
      .eq('user_id', user?.id)
      .order('created_at', { ascending: false });

    if (error) {
      console.error('Failed to fetch documents:', error);
    } else {
      setDocuments(data || []);
    }
    setLoading(false);
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Delete this document and all its data? This cannot be undone.')) return;

    setDeletingId(id);
    const { error } = await supabase.from('documents').delete().eq('id', id);
    if (error) {
      alert('Failed to delete document');
    } else {
      setDocuments(prev => prev.filter(d => d.id !== id));
    }
    setDeletingId(null);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <section>
      <h2 className="text-lg font-semibold mb-4">Your Documents</h2>
      {documents.length === 0 ? (
        <div className="rounded-lg border bg-card p-8 text-center">
          <FileText className="h-12 w-12 mx-auto text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No documents yet. Upload a PDF to get started.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {documents.map(doc => (
            <div
              key={doc.id}
              className="flex items-center justify-between rounded-lg border bg-card p-4 shadow-sm transition-shadow hover:shadow-md"
            >
              <Link
                href={`/d/${doc.id}`}
                className="flex items-center gap-4 flex-1 min-w-0"
              >
                <FileText className="h-8 w-8 text-primary flex-shrink-0" />
                <div className="min-w-0">
                  <p className="font-medium truncate">{doc.title}</p>
                  <div className="flex items-center gap-3 text-sm text-muted-foreground mt-1">
                    <span>{doc.page_count ? `${doc.page_count} pages` : 'Processing...'}</span>
                    <span>•</span>
                    <span>{formatDate(doc.created_at)}</span>
                    <span
                      className={cn(
                        'px-2 py-0.5 rounded-full text-xs font-medium',
                        getStatusColor(doc.status)
                      )}
                    >
                      {doc.status.replace('_', ' ')}
                    </span>
                  </div>
                </div>
              </Link>
              <div className="flex items-center gap-2">
                <Link
                  href={`/d/${doc.id}`}
                  className="p-2 hover:bg-accent rounded-lg transition-colors"
                  aria-label="Open dashboard"
                >
                  <ChevronRight className="h-4 w-4" />
                </Link>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => handleDelete(doc.id)}
                  disabled={deletingId === doc.id}
                  className="text-destructive hover:bg-destructive/10"
                >
                  {deletingId === doc.id ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Trash2 className="h-4 w-4" />
                  )}
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}