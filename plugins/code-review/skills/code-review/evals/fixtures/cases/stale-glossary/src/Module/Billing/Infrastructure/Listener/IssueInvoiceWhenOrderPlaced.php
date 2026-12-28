<?php

declare(strict_types=1);

namespace App\Module\Billing\Infrastructure\Listener;

use App\Module\Billing\Application\IssueInvoice;
use App\Module\Billing\Application\IssueInvoiceHandler;
use App\Module\Order\Contract\OrderPlacedNotice;
use Symfony\Component\EventDispatcher\Attribute\AsEventListener;

#[AsEventListener]
final readonly class IssueInvoiceWhenOrderPlaced
{
    public function __construct(private IssueInvoiceHandler $issueInvoice)
    {
    }

    public function __invoke(OrderPlacedNotice $notice): void
    {
        ($this->issueInvoice)(new IssueInvoice(orderId: $notice->orderId, total: $notice->total));
    }
}
