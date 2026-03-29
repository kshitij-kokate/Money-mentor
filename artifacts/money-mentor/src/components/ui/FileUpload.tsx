import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { UploadCloud, File, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface FileUploadProps {
  onUpload: (base64: string, fileName: string) => void;
  isLoading?: boolean;
  accept?: Record<string, string[]>;
  title?: string;
  description?: string;
}

export function FileUpload({ 
  onUpload, 
  isLoading, 
  accept = { 'application/pdf': ['.pdf'] },
  title = "Upload your statement",
  description = "Drag & drop your PDF file here, or click to browse"
}: FileUploadProps) {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    setError(null);
    const selected = acceptedFiles[0];
    if (!selected) return;

    if (selected.size > 10 * 1024 * 1024) {
      setError("File is too large. Maximum size is 10MB.");
      return;
    }

    setFile(selected);

    const reader = new FileReader();
    reader.onload = () => {
      const base64String = (reader.result as string).split(',')[1];
      onUpload(base64String, selected.name);
    };
    reader.onerror = () => {
      setError("Failed to read file.");
    };
    reader.readAsDataURL(selected);
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept,
    maxFiles: 1,
    disabled: isLoading
  });

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={cn(
          "relative group overflow-hidden rounded-2xl border-2 border-dashed p-10 transition-all duration-300 ease-out cursor-pointer flex flex-col items-center justify-center min-h-[280px] bg-card/40 hover:bg-card/80",
          isDragActive ? "border-primary bg-primary/5" : "border-border hover:border-primary/50",
          isLoading ? "opacity-50 cursor-not-allowed pointer-events-none" : "",
          error ? "border-destructive/50 bg-destructive/5" : ""
        )}
      >
        <input {...getInputProps()} />
        
        {/* Glow effect on hover */}
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />

        {isLoading ? (
          <div className="flex flex-col items-center gap-4 text-primary relative z-10">
            <Loader2 className="w-12 h-12 animate-spin" />
            <div className="text-center">
              <p className="font-semibold text-lg text-foreground">Analyzing Document...</p>
              <p className="text-sm text-muted-foreground mt-1">Our AI is extracting the financial data</p>
            </div>
          </div>
        ) : file && !error ? (
          <div className="flex flex-col items-center gap-4 text-emerald-500 relative z-10">
            <div className="w-16 h-16 rounded-full bg-emerald-500/10 flex items-center justify-center">
              <CheckCircle2 className="w-8 h-8" />
            </div>
            <div className="text-center">
              <p className="font-semibold text-lg text-foreground">{file.name}</p>
              <p className="text-sm text-muted-foreground mt-1">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-4 relative z-10">
            <div className={cn(
              "w-16 h-16 rounded-full flex items-center justify-center transition-colors duration-300",
              isDragActive ? "bg-primary/20 text-primary" : "bg-secondary text-muted-foreground group-hover:bg-primary/10 group-hover:text-primary",
              error ? "bg-destructive/10 text-destructive" : ""
            )}>
              {error ? <AlertCircle className="w-8 h-8" /> : <UploadCloud className="w-8 h-8" />}
            </div>
            <div className="text-center">
              <p className="font-semibold text-lg text-foreground">{error ? "Upload Failed" : title}</p>
              <p className="text-sm text-muted-foreground mt-1 max-w-sm mx-auto">
                {error || description}
              </p>
            </div>
            {!error && (
              <button className="mt-4 px-6 py-2.5 rounded-xl bg-secondary text-foreground font-semibold shadow-sm hover:bg-secondary/80 transition-colors">
                Select File
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
