import 'axios'

declare module 'axios' {
  interface AxiosRequestConfig<D = any, P = any> {
    _retry?: boolean
  }

  interface InternalAxiosRequestConfig<D = any, P = any> {
    _retry?: boolean
  }
}
