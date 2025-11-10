/**
 * Cart Store - Zustand
 * Global state management for shopping cart
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface CartItem {
  product_id: string;
  product_name: string;
  quantity: number;
  price: number | string;
}

interface CartState {
  items: CartItem[];
  total: number;
  setCart: (items: CartItem[], total: number) => void;
  addItem: (item: CartItem) => void;
  updateQuantity: (productId: string, quantity: number) => void;
  removeItem: (productId: string) => void;
  clearCart: () => void;
}

export const useCartStore = create<CartState>()(
  persist((set) => ({
  items: [],
  total: 0,
  
  setCart: (items, total) => set({ items, total }),
  
  addItem: (item) =>
    set((state) => {
      const existingItem = state.items.find((i) => i.product_id === item.product_id);
      if (existingItem) {
        return {
          items: state.items.map((i) =>
            i.product_id === item.product_id
              ? { ...i, quantity: i.quantity + item.quantity }
              : i
          ),
          total: state.total + item.price * item.quantity,
        };
      }
      return {
        items: [...state.items, item],
        total: state.total + item.price * item.quantity,
      };
    }),
  
  updateQuantity: (productId, quantity) =>
    set((state) => {
      const item = state.items.find((i) => i.product_id === productId);
      if (!item) return state;
      
      const priceDiff = (quantity - item.quantity) * item.price;
      return {
        items: state.items.map((i) =>
          i.product_id === productId ? { ...i, quantity } : i
        ),
        total: state.total + priceDiff,
      };
    }),
  
  removeItem: (productId) =>
    set((state) => {
      const item = state.items.find((i) => i.product_id === productId);
      if (!item) return state;
      
      return {
        items: state.items.filter((i) => i.product_id !== productId),
        total: state.total - item.price * item.quantity,
      };
    }),
  
  clearCart: () => set({ items: [], total: 0 }),
}), {
  name: 'cart-storage',
}));

