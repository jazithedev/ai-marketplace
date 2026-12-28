<?php

declare(strict_types=1);

namespace App\Module\Order\Contract;

interface OrderDetailsProvider
{
    public function forOrder(string $orderId): OrderDetails;
}
