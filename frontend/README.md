# 🛒 MicroShop Frontend

**Modern E-Commerce UI** built with **Next.js 14**, **Shadcn/ui**, and **TailwindCSS**

---

## 🚀 **Technology Stack**

### **Core**
- ⚡ **Next.js 14** (App Router + Server Components)
- ⚛️ **React 18** (Latest features)
- 📘 **TypeScript** (Type safety)
- 🎨 **TailwindCSS v4** (Modern styling)

### **UI Components**
- 🧩 **Shadcn/ui** (Beautiful, accessible components)
- 🎭 **Lucide React** (Modern icons)
- 📋 **React Hook Form** (Form management)
- ✅ **Zod** (Schema validation)

### **State Management**
- 🐻 **Zustand** (Lightweight state)
- 💾 **Zustand Persist** (Persistent storage)

### **API Integration**
- 🌐 **Axios** (HTTP client)
- 🔗 **API Gateway** (localhost:3000)

---

## 📁 **Project Structure**

```
frontend/
├── src/
│   ├── app/                    # Next.js App Router
│   │   ├── page.tsx           # Home page
│   │   ├── login/             # Login page
│   │   ├── register/          # Registration page
│   │   ├── products/          # Product listing
│   │   ├── cart/              # Shopping cart
│   │   ├── checkout/          # Checkout flow
│   │   ├── orders/            # Order history
│   │   └── profile/           # User profile
│   │
│   ├── components/
│   │   ├── ui/                # Shadcn/ui components
│   │   └── layout/            # Layout components
│   │       └── Navbar.tsx     # Navigation bar
│   │
│   ├── lib/
│   │   ├── api.ts             # API client + endpoints
│   │   └── utils.ts           # Utility functions
│   │
│   └── store/
│       ├── auth.ts            # Auth state (Zustand)
│       └── cart.ts            # Cart state (Zustand)
│
├── public/                     # Static assets
├── .env.local                  # Environment variables
└── package.json
```

---

## 🎨 **Features Implemented**

### ✅ **Authentication**
- [x] User Registration (with validation)
- [x] User Login (JWT tokens)
- [x] Persistent auth state
- [x] Protected routes
- [x] Auto-logout on 401

### ✅ **Products**
- [x] Product listing (grid view)
- [x] Product details
- [x] Category filtering
- [x] Search functionality
- [x] Stock availability badges

### ✅ **Shopping Cart**
- [x] Add to cart
- [x] Update quantity
- [x] Remove items
- [x] Cart persistence
- [x] Real-time total calculation
- [x] Empty cart state

### ✅ **UI/UX**
- [x] Responsive design (mobile-first)
- [x] Modern, clean interface
- [x] Loading skeletons
- [x] Toast notifications
- [x] Form validation
- [x] Accessible components

---

## 🔧 **Setup & Installation**

### **Prerequisites**
- Node.js 20.x
- npm or yarn
- Backend services running (localhost:3000)

### **Installation**

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Create .env.local file
echo "NEXT_PUBLIC_API_URL=http://localhost:3000" > .env.local

# Run development server
npm run dev
```

### **Access**
- Frontend: http://localhost:3001
- API Gateway: http://localhost:3000

---

## 📡 **API Integration**

### **Gateway Endpoints**

All API calls go through **API Gateway** (localhost:3000):

```typescript
// Auth
POST /api/auth/register
POST /api/auth/login
POST /api/auth/refresh

// Products
GET /api/products/
GET /api/products/{id}
GET /api/products/categories

// Cart
GET /api/cart/?user_id={userId}
POST /api/cart/items?user_id={userId}
PUT /api/cart/items/{productId}?user_id={userId}
DELETE /api/cart/items/{productId}?user_id={userId}

// Orders
POST /api/orders/
GET /api/orders/?user_id={userId}
GET /api/orders/{id}

// Payments
POST /api/payments/process
GET /api/payments/{id}

// Reviews
GET /api/reviews/?product_id={productId}
POST /api/reviews/
```

### **API Client Usage**

```typescript
import { authAPI, productAPI, cartAPI } from '@/lib/api';

// Login
const response = await authAPI.login({ email, password });

// Get products
const products = await productAPI.getProducts();

// Add to cart
await cartAPI.addItem(userId, { product_id, quantity, price });
```

---

## 🎭 **State Management**

### **Auth Store (Zustand)**

```typescript
import { useAuthStore } from '@/store/auth';

function MyComponent() {
  const { user, isAuthenticated, setAuth, logout } = useAuthStore();
  
  // Use auth state
  if (!isAuthenticated) {
    return <LoginPrompt />;
  }
  
  return <div>Welcome, {user?.username}!</div>;
}
```

### **Cart Store (Zustand)**

```typescript
import { useCartStore } from '@/store/cart';

function Cart() {
  const { items, total, addItem, removeItem } = useCartStore();
  
  return (
    <div>
      <p>Total: ${total}</p>
      {items.map(item => (
        <CartItem key={item.product_id} {...item} />
      ))}
    </div>
  );
}
```

---

## 🎨 **Styling with TailwindCSS**

### **Utility Classes**

```tsx
// Card with shadow and rounded corners
<div className="rounded-lg shadow-md p-6 bg-white">

// Responsive grid
<div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">

// Button variants (Shadcn)
<Button variant="default">Primary</Button>
<Button variant="outline">Secondary</Button>
<Button variant="ghost">Ghost</Button>
```

### **Theme Customization**

Modify `tailwind.config.ts` for custom colors:

```typescript
theme: {
  extend: {
    colors: {
      primary: 'hsl(var(--primary))',
      // Add custom colors
    }
  }
}
```

---

## 📱 **Pages Overview**

### **Home Page** (`/`)
- Hero section
- Feature highlights
- CTA buttons

### **Products** (`/products`)
- Grid layout
- Product cards
- Filtering & search
- Add to cart

### **Cart** (`/cart`)
- Cart items list
- Quantity controls
- Order summary
- Checkout button

### **Login** (`/login`)
- Email + password form
- Form validation
- Error handling

### **Register** (`/register`)
- Multi-field form
- Validation (Zod schema)
- Success redirect

---

## 🔐 **Authentication Flow**

```
1. User enters credentials → /login
2. POST /api/auth/login
3. Receive JWT token + user data
4. Store in Zustand + localStorage
5. Add token to axios headers
6. Navigate to home/products
7. Protected routes check auth status
```

### **Protected Routes**

```typescript
'use client';

import { useAuthStore } from '@/store/auth';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

export default function ProtectedPage() {
  const { isAuthenticated } = useAuthStore();
  const router = useRouter();
  
  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
    }
  }, [isAuthenticated, router]);
  
  if (!isAuthenticated) return null;
  
  return <YourContent />;
}
```

---

## 🧪 **Testing**

```bash
# Run development server
npm run dev

# Build for production
npm run build

# Start production server
npm start

# Run linter
npm run lint
```

---

## 🚀 **Deployment**

### **Vercel (Recommended)**

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Production deployment
vercel --prod
```

### **Environment Variables**

Set in Vercel dashboard:
- `NEXT_PUBLIC_API_URL` - Your production API Gateway URL

---

## 📚 **Component Library (Shadcn/ui)**

### **Installed Components**

- ✅ Button
- ✅ Card
- ✅ Input
- ✅ Form
- ✅ Select
- ✅ Dialog
- ✅ Dropdown Menu
- ✅ Badge
- ✅ Avatar
- ✅ Skeleton
- ✅ Tabs
- ✅ Separator
- ✅ Sheet
- ✅ Sonner (Toast)

### **Add More Components**

```bash
npx shadcn@latest add [component-name]
```

---

## 🎯 **Next Steps (TODO)**

### **High Priority**
- [ ] Checkout page (payment form)
- [ ] Order history page
- [ ] User profile page
- [ ] Product detail page (with reviews)
- [ ] Wishlist functionality

### **Medium Priority**
- [ ] Address management
- [ ] Order tracking
- [ ] Product filters (price, category)
- [ ] Search functionality
- [ ] Product images upload

### **Low Priority**
- [ ] Dark mode toggle
- [ ] Multi-language support
- [ ] PWA support
- [ ] Analytics integration

---

## 🐛 **Common Issues & Solutions**

### **Issue: API connection refused**
```bash
# Check if backend is running
curl http://localhost:3000/health

# Start backend services
cd ../
bash scripts/start-all-services.sh
```

### **Issue: Module not found**
```bash
# Clear Next.js cache
rm -rf .next

# Reinstall dependencies
npm install

# Restart dev server
npm run dev
```

### **Issue: TypeScript errors**
```bash
# Check tsconfig.json
# Ensure paths are correct

"paths": {
  "@/*": ["./src/*"]
}
```

---

## 📖 **Learn More**

- [Next.js 14 Documentation](https://nextjs.org/docs)
- [Shadcn/ui Components](https://ui.shadcn.com)
- [TailwindCSS v4](https://tailwindcss.com)
- [Zustand State Management](https://zustand-demo.pmnd.rs/)
- [React Hook Form](https://react-hook-form.com/)

---

## 🤝 **Contributing**

This frontend is part of the **MicroShop** microservices platform.

**Related Documentation:**
- Backend Services: `../README.md`
- API Gateway: `../.md/logs/GATEWAY-FIXED-SUCCESS.md`
- Architecture: `../.md/docs/02-architecture-overview.md`

---

## 📄 **License**

MIT License - Built for educational purposes

---

**Built with ❤️ using Next.js 14 + Microservices**
