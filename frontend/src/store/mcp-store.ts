import { create } from 'zustand';

export interface MCPTool {
  id: string;
  name: string;
  description: string;
  endpoint_url: string;
  auth_config?: Record<string, any>;
  parameters?: Record<string, any>;
  enabled?: boolean;
  created_at: string;
  updated_at: string;
}

export interface MCPToolExecution {
  id: string;
  tool_id: string;
  parameters: Record<string, any>;
  result?: any;
  executed_at: string;
  error_message?: string;
}

interface MCPState {
  tools: MCPTool[];
  executionHistory: MCPToolExecution[];
  isLoading: boolean;
  isExecuting: boolean;
  error: string | null;
  
  // Actions
  loadTools: () => Promise<void>;
  addTool: (tool: Omit<MCPTool, 'id' | 'created_at' | 'updated_at'>) => Promise<void>;
  removeTool: (toolName: string) => Promise<void>;
  updateTool: (toolName: string, updates: Partial<MCPTool>) => Promise<void>;
  executeTool: (toolName: string, parameters: Record<string, any>) => Promise<MCPToolExecution | null>;
  loadExecutionHistory: () => Promise<void>;
  prepareToolForChat: (toolName: string, parameters: Record<string, any>) => { mcp_tool: string; mcp_parameters: Record<string, any> };
  clearError: () => void;
}

const useMCPStore = create<MCPState>((set, get) => ({
  tools: [],
  executionHistory: [],
  isLoading: false,
  isExecuting: false,
  error: null,

  loadTools: async () => {
    set({ isLoading: true, error: null });
    try {
      const response = await fetch('/api/mcp/tools');
      
      if (!response.ok) {
        throw new Error(`Failed to load tools: ${response.statusText}`);
      }
      
      const data = await response.json();
      set({ tools: data.tools || [], isLoading: false });
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Network error loading tools';
      set({ error: errorMessage, isLoading: false });
    }
  },

  addTool: async (tool: Omit<MCPTool, 'id' | 'created_at' | 'updated_at'>) => {
    try {
      const response = await fetch('/api/mcp/tools', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(tool),
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `Failed to add tool: ${response.statusText}`);
      }
      
      const result = await response.json();
      if (result.success) {
        await get().loadTools(); // Reload tools to get updated list
      } else {
        throw new Error(result.error || 'Failed to add tool');
      }
    } catch (error) {
      set({ error: error instanceof Error ? error.message : 'Failed to add tool' });
    }
  },

  removeTool: async (toolName: string) => {
    try {
      const response = await fetch(`/api/mcp/tools/${toolName}`, {
        method: 'DELETE',
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `Failed to remove tool: ${response.statusText}`);
      }
      
      const result = await response.json();
      if (result.success) {
        await get().loadTools(); // Reload tools to get updated list
      } else {
        throw new Error(result.error || 'Failed to remove tool');
      }
    } catch (error) {
      set({ error: error instanceof Error ? error.message : 'Failed to remove tool' });
    }
  },

  updateTool: async (toolName: string, updates: Partial<MCPTool>) => {
    try {
      const response = await fetch(`/api/mcp/tools/${toolName}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(updates),
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `Failed to update tool: ${response.statusText}`);
      }
      
      const result = await response.json();
      if (result.success) {
        await get().loadTools(); // Reload tools to get updated list
      } else {
        throw new Error(result.error || 'Failed to update tool');
      }
    } catch (error) {
      set({ error: error instanceof Error ? error.message : 'Failed to update tool' });
    }
  },

  executeTool: async (toolName: string, parameters: Record<string, any>) => {
    set({ isExecuting: true, error: null });
    try {
      const response = await fetch(`/api/mcp/tools/${toolName}/execute`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ parameters }),
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `Failed to execute tool: ${response.statusText}`);
      }
      
      const result = await response.json();
       if (result.success) {
         const execution: MCPToolExecution = {
           id: Date.now().toString(),
           tool_id: toolName,
           parameters,
           result: result.result,
           executed_at: new Date().toISOString(),
           error_message: undefined
         };
         
         set((state) => ({
           executionHistory: [...state.executionHistory, execution],
           isExecuting: false,
           error: null,
         }));
         
         return execution;
       } else {
         throw new Error(result.error || 'Tool execution failed');
       }
     } catch (error) {
       const errorMessage = error instanceof Error ? error.message : 'Failed to execute tool';
       const execution: MCPToolExecution = {
         id: Date.now().toString(),
         tool_id: toolName,
         parameters,
         result: null,
         executed_at: new Date().toISOString(),
         error_message: errorMessage
       };
       
       set((state) => ({
         executionHistory: [...state.executionHistory, execution],
         isExecuting: false,
         error: errorMessage,
       }));
       
       return execution;
    }
  },

  prepareToolForChat: (toolName: string, parameters: Record<string, any>) => {
    return {
      mcp_tool: toolName,
      mcp_parameters: parameters
    };
  },

   loadExecutionHistory: async () => {
     try {
       const response = await fetch('/api/mcp/executions');
       
       if (!response.ok) {
         throw new Error(`Failed to load execution history: ${response.statusText}`);
       }
       
       const result = await response.json();
       const executions = result.executions || [];
       set({ executionHistory: executions, error: null });
     } catch (error) {
       set({ error: error instanceof Error ? error.message : 'Failed to load execution history' });
     }
   },

  clearError: () => set({ error: null }),
}));

export { useMCPStore };
export default useMCPStore;