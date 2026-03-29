import { useMutation, useQueryClient } from "@tanstack/react-query";
import { 
  uploadPortfolioPdf, 
  uploadForm16Pdf, 
  createFirePlan,
  type PdfUploadRequest,
  type FirePlanRequest,
  type PortfolioAnalysisResult,
  type TaxAnalysisResult,
  type FirePlanResult
} from "@workspace/api-client-react";

function persistLatestAgentRunId(agentRunId: string | null | undefined): void {
  if (!agentRunId || typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem("moneyMentor:lastAgentRunId", agentRunId);
}

// Wrap the generated API client hooks with our own application-specific logic if needed,
// or just re-export / use them directly. We provide consistent mutation patterns here.

export function usePortfolioUpload() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: PdfUploadRequest): Promise<PortfolioAnalysisResult> => {
      // In a real app we might intercept the error, but we let it throw so components can catch it
      return uploadPortfolioPdf(data);
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['portfolioAnalysis'], data);
      persistLatestAgentRunId(data.agentRunId);
    }
  });
}

export function useTaxUpload() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: PdfUploadRequest): Promise<TaxAnalysisResult> => {
      return uploadForm16Pdf(data);
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['taxAnalysis'], data);
      persistLatestAgentRunId(data.agentRunId);
    }
  });
}

export function useFirePlanner() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: FirePlanRequest): Promise<FirePlanResult> => {
      return createFirePlan(data);
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['firePlan'], data);
      persistLatestAgentRunId(data.agentRunId);
    }
  });
}
