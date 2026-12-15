'use client';

import { useSupabase } from '@/lib/supabase-provider';
import { useUser } from '@supabase/auth-helpers-react';
import { UploadCard } from '@/components/upload/UploadCard';
import { DocumentList } from '@/components/upload/DocumentList';
import { Button } from '@/components/ui/button';
import { Loader2 } from 'lucide-react';

export default function LibraryPage() {
  const supabase = useSupabase();
  const { user, isLoading } = useUser();

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Button asChild className="w-full max-w-xs">
          <a href="/login">Sign in to continue</a>
        </Button>
      </div>
    );
  }

  return (
    <main className="container mx-auto px-4 py-8 max-w-4xl">
      <header className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">NurseDeck</h1>
        <p className="text-muted-foreground mt-1">Upload a PDF and get a structured, verified study dashboard.</p>
      </header>

      <UploadCard />

      <section className="mt-8">
        <DocumentList />
      </section>
    </main>
  );
}