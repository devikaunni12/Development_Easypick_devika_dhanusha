
from django.shortcuts import render, redirect
from seller.models import SellerProfile,Product
from customer.models import Order,OrderItem
from django.db.models import Q
from django.http import JsonResponse
from django.contrib import messages
from core.models import *
from core.models import Category
from django.contrib.auth.decorators import login_required


@login_required
def admin_dashboard_view(request):

    # 🔒 Restrict access
    if not (request.user.is_superuser or request.user.role == "ADMIN"):
        return redirect("mainhome")   # NOT login

    query = request.GET.get("q")

    total_sellers = SellerProfile.objects.count()
    total_products = Product.objects.count()
    orders = Order.objects.select_related('customer').order_by('-order_date')
    sellers = SellerProfile.objects.all()

    if query:
        orders = orders.filter(
            Q(order_id__icontains=query) |
            Q(customer__first_name__icontains=query) |
            Q(customer__last_name__icontains=query)
        )

        sellers = sellers.filter(
            Q(store_name__icontains=query) |
            Q(user__first_name__icontains=query) |
            Q(user__username__icontains=query)
        )

    orders = orders[:10]

    data = {
        "total_sellers": total_sellers,
        "total_products": total_products,
        "orders": orders,
        "sellers": sellers,
    }

    return render(request, "admin-app/admindashboard.html", data)

def seller_management(request):
    status = request.GET.get("status", "PENDING")
    search = request.GET.get("search", "")

    # Base queryset
    sellers = SellerProfile.objects.all()

    # Apply search filter
    if search:
        sellers = sellers.filter(
            Q(store_name__icontains=search) |
            Q(user__username__icontains=search)
        )
    else:
        sellers = sellers.filter(status=status)

    # Status tabs for filter bar
    status_tabs = [
        {"key": "PENDING", "label": "Pending"},
        {"key": "APPROVED", "label": "Approved"},
        {"key": "REJECTED", "label": "Rejected"},
    ]

    context = {
        "sellers": sellers,
        "status": status,
        "search": search,
        "status_tabs": status_tabs,
    }

    return render(request, "admin-app/sellermanage.html", context)


def approve_seller(request, seller_id):
    seller = SellerProfile.objects.get(id=seller_id)
    seller.status = "APPROVED"
    seller.save()
    return redirect("seller_management")


def reject_seller(request, seller_id):
    seller = SellerProfile.objects.get(id=seller_id)
    seller.status = "REJECTED"
    seller.save()
    return redirect("seller_management")
def search_sellers(request):

    query = request.GET.get("q")

    sellers = SellerProfile.objects.filter(store_name__icontains=query)[:5]

    data = []

    for seller in sellers:
        data.append({
            "name": seller.user.username,
            "store": seller.store_name,
            "email": seller.user.email
        })

    return JsonResponse(data, safe=False)

def product_management(request):
    # Get current status from query params, default to 'PENDING'
    status = request.GET.get("status", "PENDING")
    search = request.GET.get("search", "")

    # Start with all products
    products = Product.objects.all()

    # Filter products by search term
    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(seller__store_name__icontains=search)
        )
    else:
        # If no search term, filter by status
        products = products.filter(status=status)

    # Status tabs for template
    status_tabs = [
        {'key': 'PENDING', 'label': 'Pending'},
        {'key': 'APPROVED', 'label': 'Approved'},
        {'key': 'REJECTED', 'label': 'Rejected'},
    ]

    context = {
        "products": products,
        "status": status,
        "search": search,
        "status_tabs": status_tabs,
    }

    return render(request, "admin-app/productsmanagement.html", context)


def approve_product(request, product_id):

    product = Product.objects.get(id=product_id)
    product.status = "APPROVED"
    product.save()

    return redirect("product_approvals")


def reject_product(request, product_id):

    product = Product.objects.get(id=product_id)
    product.status = "REJECTED"
    product.save()

    return redirect("product_approvals")

def order_management(request):
    status = request.GET.get("status", "All")
    search = request.GET.get("search", "")

    # Build the queryset
    if status != "All":
        orders = Order.objects.filter(status=status).select_related("customer")
    else:
        orders = Order.objects.all().select_related("customer")
    
    if search:
        orders = orders.filter(
            Q(order_id__icontains=search) |
            Q(customer__first_name__icontains=search) |
            Q(customer__last_name__icontains=search) |
            Q(phone__icontains=search)
        )

    # # Define status filter tabs
    # status_tabs = [
    #     {'key': 'All', 'label': 'All'},
    #     {'key': 'Pending', 'label': 'Pending'},
    #     {'key': 'Confirmed', 'label': 'Confirmed'},
    #     {'key': 'Delivered', 'label': 'Delivered'},
    # ]

    context = {
        "orders": orders,
        "status": status,
        "search": search,
        # "status_tabs": status_tabs,
    }

    return render(request, "admin-app/ordermanagement.html", context)
def ship_order(request, order_id):

    order = Order.objects.get(id=order_id)
    order.status = "SHIPPED"
    order.save()

    return redirect("order_management")

def deliver_order(request, order_id):

    order = Order.objects.get(id=order_id)
    order.status = "DELIVERED"
    order.save()

    return redirect("order_management")

def cancel_order(request, order_id):

    order = Order.objects.get(id=order_id)
    order.status = "CANCELLED"
    order.save()
    return redirect("order_management")








def user_view(request):
    if not request.user.is_authenticated or not request.user.is_superuser:
        messages.error(request, "You are not authorized as admin")
        return redirect('admin_login')
    total_user=User.objects.count()
    active=User.objects.filter(is_active=True).count()
    users=User.objects.all()
    return render(request,'admin-app/admin_user.html',{"count":total_user,"active":active,"user":users})



def admin_category(request):
    if not request.user.is_authenticated or not request.user.is_superuser:
        messages.error(request, "You are not authorized as admin")
        return redirect('admin_login')
    categories = Category.objects.prefetch_related('subcategory_set').all()
    return render(request, 'admin-app/admin_category.html', {'categories': categories})

def add_category(request):
    categories = Category.objects.all()
    if request.method == "POST":
        category = Category()
        category.category_name = request.POST.get("category_name")
        category.category_description = request.POST.get("category_description")
        image = request.FILES.get('category_image')
        if image:
            category.category_image = image
        category.created_at = request.POST.get("created_at")
        category.slug = request.POST.get("slug")
        category.is_active = '_save' in request.POST or '_addanother' in request.POST or '_continue' in request.POST
        category.save()
        
        parent_id = request.POST.get('category')
        if parent_id:
            from core.models import SubCategory
            subcategory = SubCategory()
            subcategory.category_id = int(parent_id)
            subcategory.subcategory_name = category.category_name
            subcategory.subcategory_description = category.category_description
            subcategory.subcategory_image = category.category_image
            subcategory.created_at = category.created_at
            subcategory.slug = category.slug
            subcategory.is_active = True
            subcategory.save()
            messages.success(request, f'Subcategory "{category.category_name}" added under parent category!')
        else:
            messages.success(request, 'Category added successfully!')
        
        if '_addanother' in request.POST:
            messages.info(request, 'Ready to add another!')
            return render(request, 'admin/add_category.html', {'categories': categories})
        elif '_continue' in request.POST:
            messages.info(request, 'Continue editing form.')
            return render(request, 'admin/add_category.html', {'categories': categories})
        else:
            return redirect('admin_category')
    
    return render(request, 'admin-app/add_category.html', {'categories': categories})

def delete_category(request,id):
    categroy=Category.objects.get(id=id)
    categroy.delete()
    return redirect('admin_category')

def add_user(request):
    if request.method=="POST":
        user=User()
        user.username=request.POST.get('username')
        user.password=request.POST.get('password')
        user.first_name=request.POST.get('first_name')
        user.last_name=request.POST.get('last_name')
        user.email=request.POST.get('email')
        image = request.FILES.get('profiley_image')
        if image:
            user.profile_image = image
        user.role=request.POST.get('role')
        user.phone_number=request.POST.get('phone_number')
        dob = request.POST.get('dob')
        if dob:
            user.dob=dob
        user.save()
        return redirect('admin_user')
    return render(request,'admin-app/add_user.html')

def toggle_user_status(request, user_id):
    if not request.user.is_authenticated or not request.user.is_superuser:
        messages.error(request, "You are not authorized as admin")
        return redirect('admin_login')
    
    if request.method == 'POST':
        try:
            user = User.objects.get(id=user_id)
            user.is_active = not user.is_active
            user.save()
            messages.success(request, f'User {"blocked" if user.is_active == False else "unblocked"} successfully!')
        except User.DoesNotExist:
            messages.error(request, 'User not found!')
    
    return redirect('admin_user')

def edit_category(request, category_id):
    if not request.user.is_authenticated or not request.user.is_superuser:
        messages.error(request, "You are not authorized as admin")
        return redirect('admin_login')
    
    category = Category.objects.get(id=category_id)
    
    if request.method == 'POST':
        category.category_name = request.POST.get('category_name')
        category.category_description = request.POST.get('category_description')
        if 'category_image' in request.FILES:
            category.category_image = request.FILES['category_image']
        category.slug = request.POST.get('slug')
        category.is_active = request.POST.get('is_active') == 'on'
        category.save()
        messages.success(request, 'Category updated successfully!')
        return redirect('admin_category')
    
    return render(request, 'admin-app/edit_category.html', {'category': category})