export class ApiError extends Error {
  public readonly status: number;
  public readonly data: unknown;

  constructor(message: string, status: number, data?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

export type RequestInterceptor = (url: string, init: RequestInit) => [string, RequestInit];

export type ResponseInterceptor = (response: Response) => Response | Promise<Response>;

export class ApiClient {
  private baseUrl: string;
  private defaultHeaders: Record<string, string>;
  private requestInterceptors: RequestInterceptor[] = [];
  private responseInterceptors: ResponseInterceptor[] = [];

  constructor(baseUrl: string = '/api') {
    this.baseUrl = baseUrl;
    this.defaultHeaders = { 'Content-Type': 'application/json' };
  }

  addRequestInterceptor(interceptor: RequestInterceptor): void {
    this.requestInterceptors.push(interceptor);
  }

  addResponseInterceptor(interceptor: ResponseInterceptor): void {
    this.responseInterceptors.push(interceptor);
  }

  private async request<T>(method: string, path: string, body?: unknown): Promise<T> {
    let url = `${this.baseUrl}${path}`;
    let init: RequestInit = {
      method,
      headers: { ...this.defaultHeaders },
    };

    if (body !== undefined) {
      init.body = JSON.stringify(body);
    }

    for (const interceptor of this.requestInterceptors) {
      [url, init] = interceptor(url, init);
    }

    let response: Response;
    try {
      response = await fetch(url, init);
    } catch {
      throw new ApiError('Network error: unable to reach server', 0);
    }

    for (const interceptor of this.responseInterceptors) {
      response = await interceptor(response);
    }

    if (!response.ok) {
      const data = await this.parseErrorBody(response);
      throw new ApiError(`Request failed with status ${response.status}`, response.status, data);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return response.json() as Promise<T>;
  }

  private async parseErrorBody(response: Response): Promise<unknown | undefined> {
    try {
      return await response.json();
    } catch {
      return undefined;
    }
  }

  get<T>(path: string): Promise<T> {
    return this.request<T>('GET', path);
  }

  post<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>('POST', path, body);
  }

  put<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>('PUT', path, body);
  }

  patch<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>('PATCH', path, body);
  }

  delete<T>(path: string): Promise<T> {
    return this.request<T>('DELETE', path);
  }
}

export const apiClient = new ApiClient();
