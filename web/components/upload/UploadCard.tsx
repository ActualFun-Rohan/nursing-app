'use client';

import { useState, useCallback } from 'react';
import { useSupabase } from '@/lib/supabase-provider';
import { useUser } from '@supabase/auth-helpers-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { cn, formatFileSize } from '@/lib/utils';
import { Loader2, FileText, AlertCircle, CheckCircle } from 'lucide-react';

const MAX_PDF_MB = Number(process.env.NEXT_PUBLIC_MAX_PDF_MB || 50);
const MAX_PDF_BYTES = MAX_PDF_MB * 1024 * 1024;

export function UploadCard() {
  const supabase = useSupabase();
  const { user } = useUser();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [fileHash, setFileHash] = useState<string | null>(null);

  const computeHash = useCallback(async (file: File): Promise<string> => {
    const buffer = await file.arrayBuffer();
    const hashBuffer = await crypto.subtle.digest('SHA-256', buffer);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
  }, []);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (!selectedFile) return;

    setError(null);
    setSuccess(null);

    if (selectedFile.type !== 'application/pdf') {
      setError('Please select a PDF file.');
      return;
    }

    if (selectedFile.size > MAX_PDF_BYTES) {
      setError(`File size exceeds ${MAX_PDF_MB}MB limit.`);
      return;
    }

    setFile(selectedFile);
    setFileHash(null);

    const hash = await computeHash(selectedFile);
    setFileHash(hash);
  };

  const handleUpload = async () => {
    if (!file || !user || !fileHash) return;

    setUploading(true);
    setProgress(0);
    setError(null);

    try {
      const documentId = crypto.randomUUID();
      const storagePath = `${user.id}/${documentId}.pdf`;

      const { data: uploadData, error: uploadError } = await supabase.storage
        .from('pdfs')
        .upload(storagePath, file, {
          cacheControl: '3600',
          upsert: false,
        });

      if (uploadError) throw uploadError;

      setProgress(50);

      const { error: docError } = await supabase.from('documents').insert({
        id: documentId,
        user_id: user.id,
        title: file.name.replace(/\.pdf$/i, ''),
        storage_path: storagePath,
        file_sha256: fileHash,
        status: 'queued',
      });

      if (docError) {
        if (docError.code === '23505') {
          setSuccess('This PDF is already in your library.');
          await supabase.storage.from('pdfs').remove([storagePath]);
        } else {
          throw docError;
        }
      } else {
        const { error: jobError } = await supabase.from('jobs').insert({
          document_id: documentId,
          type: 'ingest',
          status: 'queued',
        });
        if (jobError) throw jobError;

        setSuccess('Upload complete! Processing will begin shortly.');
        setFile(null);
        setFileHash(null);
        (e.target as HTMLInputElement).value = '';
      }

      setProgress(100);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="rounded-lg border bg-card p-6 shadow-sm">
      <h2 className="text-lg font-semibold mb-4">Upload PDF</h2>

      {error && (
        <Alert className="mb-4" variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {success && (
        <Alert className="mb-4" variant="default">
          <CheckCircle className="h-4 w-4" />
          <AlertDescription>{success}</AlertDescription>
        </Alert>
      )}

      {!file ? (
        <div className="space-y-4">
          <Label htmlFor="pdf-upload" className="block">
            <input
              id="pdf-upload"
              type="file"
              accept=".pdf"
              onChange={handleFileChange}
              className="sr-only"
            />
            <Button variant="outline" className="w-full justify-center gap-2" disabled={uploading}>
              <FileText className="h-4 w-4" />
              Choose PDF (max {MAX_PDF_MB}MB)
            </Button>
          </Label>
          <p className="text-sm text-muted-foreground text-center">
            PDFs up to {MAX_PDF_MB}MB • Scanned pages will be OCR'd • Processing takes 2–10 minutes
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="flex items-center justify-between p-4 bg-muted rounded-lg">
            <div className="flex items-center gap-3">
              <FileText className="h-6 w-6 text-primary" />
              <div>
                <p className="font-medium truncate max-w-[200px]">{file.name}</p>
                <p className="text-sm text-muted-foreground">{formatFileSize(file.size)}</p>
              </div>
            </div>
            <Button variant="ghost" size="sm" onClick={() => setFile(null)}>
              Remove
            </Button>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Uploading...</span>
              <span>{progress}%</span>
            </div>
            <div className="h-2 bg-muted rounded-full overflow-hidden">
              <div
                className="h-full bg-primary transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          <Button className="w-full" onClick={handleUpload} disabled={uploading || progress < 100}>
            {uploading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Uploading...
              </>
            ) : (
              'Start Upload'
            )}
          </Button>
        </div>
      )}
    </div>
  );
}