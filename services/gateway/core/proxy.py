"""Proxy requests to microservices"""
import httpx
from fastapi import Request, Response
from core.config import settings

async def proxy_request(request: Request, service_url: str, path: str) -> Response:
    """Proxy request to microservice"""
    url = f"{service_url}{path}"
    
    # Forward headers
    headers = dict(request.headers)
    headers.pop("host", None)  # Remove host header
    
    async with httpx.AsyncClient() as client:
        # Forward request
        response = await client.request(
            method=request.method,
            url=url,
            headers=headers,
            content=await request.body(),
            params=request.query_params,
            timeout=30.0
        )
        
        # Return response
        return Response(
            content=response.content,
            status_code=response.status_code,
            headers=dict(response.headers)
        )

