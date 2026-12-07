def account_navigation(request):
    user = request.user
    return {"can_review_recommendations": user.has_perm("agenda.review_recommendation")}
